export const state = {
  user: null,
  categories: [],
  catalog: [],
  flashDeals: [],
  recommendations: [],
  matrixStats: null,
  wishlistSkus: new Set(),
  wishlistItems: [],
  cart: {
    items: [],
    item_count: 0,
    applied_coupon_code: null,
    pricing: {
      original_cents: 0,
      subtotal_cents: 0,
      flash_savings_cents: 0,
      squad_savings_cents: 0,
      coupon_discount_cents: 0,
      shipping_cents: 0,
      final_total_cents: 0,
      applied_coupon: null,
    },
    undo_depth: 0,
    redo_depth: 0,
    can_undo: false,
    can_redo: false,
  },
  squadDrops: [],
  activeSquadDropId: null,
  wheelCoupons: [],
  userCoupons: [],
  lastWonCoupon: null,
  orders: [],
  filters: {
    q: "",
    category: "",
    maxPriceCents: 10000,
    flashOnly: false,
    sort: "best_selling",
  },
  activeProduct: null,
};

const listeners = new Map();

export function on(eventName, fn) {
  if (!listeners.has(eventName)) {
    listeners.set(eventName, new Set());
  }
  listeners.get(eventName).add(fn);
  return () => listeners.get(eventName)?.delete(fn);
}

export function emit(eventName, detail = null) {
  const set = listeners.get(eventName);
  if (!set) return;
  for (const fn of set) {
    fn(detail);
  }
}

export function formatCents(cents) {
  const num = Number(cents || 0) / 100;
  return `$${num.toFixed(2)}`;
}

export function clearNode(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, val] of Object.entries(props)) {
    if (val === undefined || val === null) continue;
    if (key === "className") {
      node.className = val;
    } else if (key === "text") {
      node.textContent = String(val);
    } else if (key === "dataset" && typeof val === "object") {
      for (const [dKey, dVal] of Object.entries(val)) {
        node.dataset[dKey] = String(dVal);
      }
    } else if (key.startsWith("on") && typeof val === "function") {
      node.addEventListener(key.slice(2).toLowerCase(), val);
    } else if (typeof val === "boolean") {
      if (val) node.setAttribute(key, "");
    } else {
      node.setAttribute(key, String(val));
    }
  }
  for (const child of children) {
    if (child === undefined || child === null) continue;
    if (typeof child === "string" || typeof child === "number") {
      node.appendChild(document.createTextNode(String(child)));
    } else {
      node.appendChild(child);
    }
  }
  return node;
}

export function showToast(message, variant = "info") {
  const stack = document.getElementById("toast-stack");
  const sr = document.getElementById("sr-announcer");
  if (sr) {
    sr.textContent = message;
  }
  if (!stack) return;
  const toast = el("div", { className: `toast ${variant}`, role: "status", text: message });
  stack.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 3600);
}

export function openModal(dialogId) {
  const dialog = document.getElementById(dialogId);
  if (!dialog) return;
  if (!dialog.open) {
    dialog.showModal();
  }
  if (dialogId === "cart-drawer") {
    document.getElementById("open-cart-btn")?.setAttribute("aria-expanded", "true");
  }
}

export function closeModal(dialogId) {
  const dialog = document.getElementById(dialogId);
  if (dialog && dialog.open) {
    dialog.close();
  }
}

export function setupDialogBehavior() {
  document.querySelectorAll("[data-close-dialog]").forEach((btn) => {
    btn.addEventListener("click", () => {
      closeModal(btn.dataset.closeDialog);
    });
  });

  const supportsClosedBy = "closedBy" in HTMLDialogElement.prototype;
  document.querySelectorAll("dialog").forEach((dialog) => {
    if (dialog.id === "cart-drawer") {
      dialog.addEventListener("close", () => {
        document.getElementById("open-cart-btn")?.setAttribute("aria-expanded", "false");
      });
    }
    // Light-dismiss fallback for browsers without declarative closedby="any"
    if (!supportsClosedBy) {
      dialog.addEventListener("click", (event) => {
        if (event.target !== dialog) return;
        const rect = dialog.getBoundingClientRect();
        const inside =
          rect.top <= event.clientY &&
          event.clientY <= rect.top + rect.height &&
          rect.left <= event.clientX &&
          event.clientX <= rect.left + rect.width;
        if (!inside) {
          dialog.close();
        }
      });
    }
  });
}

export function setupFormValidationAria() {
  const linkError = (input, shown) => {
    const errorId = input.dataset.error;
    if (!errorId) return;
    const ids = (input.getAttribute("aria-describedby") || "")
      .split(/\s+/)
      .filter((id) => id && id !== errorId);
    if (shown) ids.push(errorId);
    if (ids.length) {
      input.setAttribute("aria-describedby", ids.join(" "));
    } else {
      input.removeAttribute("aria-describedby");
    }
  };

  const syncControl = (target) => {
    if (!target || !target.matches || !target.matches("input, select, textarea")) {
      return;
    }
    const supportsUserInvalid = CSS.supports("selector(:user-invalid)");
    const invalid = supportsUserInvalid
      ? target.matches(":user-invalid")
      : !target.validity.valid && target.classList.contains("user-invalid-fallback");
    target.setAttribute("aria-invalid", invalid ? "true" : "false");
    linkError(target, invalid);
  };

  document.querySelectorAll("input, select, textarea").forEach((ctrl) => {
    ctrl.setAttribute("aria-invalid", "false");
  });

  document.addEventListener(
    "blur",
    (event) => {
      const target = event.target;
      if (!target || !target.checkValidity) return;
      if (!CSS.supports("selector(:user-invalid)")) {
        target.classList.toggle("user-invalid-fallback", !target.validity.valid);
      }
      syncControl(target);
    },
    true
  );

  document.addEventListener("input", (event) => {
    const target = event.target;
    if (!target || !target.checkValidity) return;
    if (!CSS.supports("selector(:user-invalid)") && target.classList.contains("user-invalid-fallback")) {
      target.classList.toggle("user-invalid-fallback", !target.validity.valid);
    }
    syncControl(target);
  });

  document.addEventListener(
    "invalid",
    (event) => {
      const target = event.target;
      if (!CSS.supports("selector(:user-invalid)")) {
        target.classList.add("user-invalid-fallback");
      }
      syncControl(target);
    },
    true
  );
}
