import { api } from "./api.js";
import {
  clearNode,
  closeModal,
  el,
  emit,
  formatCents,
  on,
  openModal,
  showToast,
  state,
} from "./state.js";

function renderCartQuickCoupons() {
  const wrap = document.getElementById("cart-quick-coupons");
  if (!wrap) return;
  clearNode(wrap);

  const unused = (state.userCoupons || []).filter((c) => !c.used);
  const suggestions = unused.length > 0 ? unused.slice(0, 4) : (state.wheelCoupons || []).slice(0, 3);
  for (const coupon of suggestions) {
    wrap.appendChild(
      el("button", {
        type: "button",
        className: "pill",
        style: "padding:3px 9px; font-size:0.75rem;",
        text: `${coupon.code} (${coupon.label})`,
        onClick: async () => {
          const input = document.getElementById("cart-coupon-input");
          if (input) input.value = coupon.code;
          await applyCouponCode(coupon.code);
        },
      })
    );
  }
}

export function renderCart() {
  const cart = state.cart;
  const badge = document.getElementById("cart-badge");
  const list = document.getElementById("cart-items-list");
  const undoBtn = document.getElementById("cart-undo-btn");
  const redoBtn = document.getElementById("cart-redo-btn");
  const histBadge = document.getElementById("cart-history-badge");
  const pricingWrap = document.getElementById("cart-pricing-breakdown");
  const checkoutBtn = document.getElementById("open-checkout-btn");

  if (badge) badge.textContent = String(cart.item_count || 0);
  if (undoBtn) undoBtn.disabled = !cart.can_undo;
  if (redoBtn) redoBtn.disabled = !cart.can_redo;
  if (histBadge) {
    histBadge.textContent = `Undo: ${cart.undo_depth || 0} | Redo: ${cart.redo_depth || 0}`;
  }
  if (checkoutBtn) {
    checkoutBtn.disabled = !cart.items || cart.items.length === 0;
  }

  if (list) {
    clearNode(list);
    if (!cart.items || cart.items.length === 0) {
      list.appendChild(
        el(
          "div",
          { className: "empty-state" },
          el("p", { text: "Your cart is empty." }),
          el("p", { className: "form-hint", text: "Add items from the catalog or click Undo if you just removed something." })
        )
      );
    } else {
      for (const item of cart.items) {
        const qtyStepper = el(
          "div",
          { className: "qty-stepper" },
          el("button", {
            type: "button",
            "aria-label": `Decrease ${item.name} quantity`,
            text: "-",
            onClick: async () => {
              try {
                if (item.quantity <= 1) {
                  state.cart = await api.removeCartItem(item.sku, item.variant);
                } else {
                  state.cart = await api.updateCartItemQty(item.sku, item.quantity - 1, item.variant);
                }
                emit("cart:updated", state.cart);
              } catch (err) {
                showToast(err.message, "error");
              }
            },
          }),
          el("span", { className: "tabular", text: String(item.quantity) }),
          el("button", {
            type: "button",
            "aria-label": `Increase ${item.name} quantity`,
            text: "+",
            onClick: async () => {
              try {
                state.cart = await api.updateCartItemQty(item.sku, item.quantity + 1, item.variant);
                emit("cart:updated", state.cart);
              } catch (err) {
                showToast(err.message, "error");
              }
            },
          })
        );

        const removeBtn = el("button", {
          type: "button",
          className: "btn btn-sm btn-danger",
          text: "Remove",
          onClick: async () => {
            try {
              state.cart = await api.removeCartItem(item.sku, item.variant);
              emit("cart:updated", state.cart);
            } catch (err) {
              showToast(err.message, "error");
            }
          },
        });

        list.appendChild(
          el(
            "article",
            { className: "cart-item-row" },
            el("img", { src: item.image_path || "/assets/products/electronics.svg", alt: item.name }),
            el(
              "div",
              { style: "display:flex; flex-direction:column; gap:6px;" },
              el("strong", { style: "font-size:0.875rem;", text: item.name }),
              el("span", { className: "form-hint", text: `Variant: ${item.variant} · ${item.sku}` }),
              el(
                "div",
                { style: "display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap;" },
                el("span", { className: "price-now tabular", text: formatCents(item.line_total_cents) }),
                qtyStepper,
                removeBtn
              )
            )
          )
        );
      }
    }
  }

  if (pricingWrap) {
    clearNode(pricingWrap);
    const p = cart.pricing || {};
    const addLine = (label, value, extraClass = "") => {
      pricingWrap.appendChild(
        el(
          "div",
          { className: `pricing-line ${extraClass}`.trim() },
          el("span", { text: label }),
          el("strong", { text: value })
        )
      );
    };
    addLine("Subtotal", formatCents(p.subtotal_cents || 0));
    if ((p.flash_savings_cents || 0) > 0) {
      addLine("Flash Deal Savings", `-${formatCents(p.flash_savings_cents)}`);
    }
    if ((p.squad_savings_cents || 0) > 0) {
      addLine("Squad Wholesale Savings", `-${formatCents(p.squad_savings_cents)}`);
    }
    if ((p.coupon_discount_cents || 0) > 0) {
      addLine(`Coupon (${p.applied_coupon || cart.applied_coupon_code})`, `-${formatCents(p.coupon_discount_cents)}`);
    } else if (cart.applied_coupon_code) {
      addLine("Applied Coupon", cart.applied_coupon_code);
    }
    addLine("Shipping", (p.shipping_cents || 0) === 0 ? "FREE" : formatCents(p.shipping_cents));
    addLine("Estimated Total", formatCents(p.final_total_cents || 0), "total");
  }

  renderCartQuickCoupons();
}

async function applyCouponCode(code) {
  const clean = (code || "").trim().toUpperCase();
  if (!clean) {
    showToast("Enter a coupon code first.", "error");
    return;
  }
  try {
    state.cart = await api.applyCoupon(clean);
    emit("cart:updated", state.cart);
    showToast(`Applied coupon ${clean}!`, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

export async function refreshCart() {
  try {
    state.cart = await api.getCart();
    renderCart();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function updateCheckoutSummary() {
  const box = document.getElementById("checkout-summary-box");
  if (!box) return;
  clearNode(box);
  const method = document.getElementById("chk-payment-method")?.value || "wallet";
  const p = state.cart.pricing || {};
  const codFee = method === "cod" ? 199 : 0;
  const finalCents = (p.final_total_cents || 0) + codFee;

  box.appendChild(el("div", { className: "label", text: "Order Payment Summary" }));
  box.appendChild(
    el("div", {
      className: "val",
      text: `${formatCents(finalCents)} (${state.cart.item_count} items${codFee ? " incl. $1.99 COD fee" : ""})`,
    })
  );
  if (state.user && method === "wallet") {
    box.appendChild(
      el("div", {
        className: "form-hint",
        text: `Temu Wallet Balance: ${formatCents(state.user.wallet_cents)}`,
      })
    );
  }
}

export async function refreshOrders() {
  const list = document.getElementById("orders-list");
  if (!list) return;
  clearNode(list);

  if (!state.user) {
    list.appendChild(el("div", { className: "empty-state", text: "Sign in or click Demo Buyer to view your orders." }));
    return;
  }

  try {
    const data = await api.listOrders();
    state.orders = data.orders || [];
    if (state.orders.length === 0) {
      list.appendChild(el("div", { className: "empty-state", text: "No orders placed yet." }));
      return;
    }

    for (const ord of state.orders) {
      const linesWrap = el("div", { style: "display:flex; flex-direction:column; gap:4px; margin-top:8px;" });
      for (const line of ord.items || []) {
        linesWrap.appendChild(
          el("div", {
            className: "form-hint tabular",
            text: `${line.quantity}x ${line.title} (${line.variant}) — ${formatCents(line.unit_cents * line.quantity)}`,
          })
        );
      }

      list.appendChild(
        el(
          "article",
          { className: "review-card", style: "margin-bottom:10px;" },
          el(
            "div",
            { style: "display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;" },
            el("strong", { className: "mono", text: ord.order_id }),
            el("span", { className: "status-chip orange", text: ord.status }),
            el("strong", { className: "tabular", text: formatCents(ord.total_cents) })
          ),
          el("div", {
            className: "form-hint",
            text: `Payment: ${ord.payment_method.toUpperCase()} (${ord.payment_ref})${ord.coupon_code ? ` · Coupon: ${ord.coupon_code}` : ""}`,
          }),
          linesWrap
        )
      );
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

export function initCartAndCheckout() {
  document.getElementById("open-cart-btn")?.addEventListener("click", async () => {
    await refreshCart();
    openModal("cart-drawer");
  });

  document.getElementById("cart-undo-btn")?.addEventListener("click", async () => {
    try {
      state.cart = await api.undoCart();
      emit("cart:updated", state.cart);
      if (state.cart.performed) {
        showToast("Undid last cart action (Lab 8 Stack ADT)");
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("cart-redo-btn")?.addEventListener("click", async () => {
    try {
      state.cart = await api.redoCart();
      emit("cart:updated", state.cart);
      if (state.cart.performed) {
        showToast("Redid cart action (Lab 8 Stack ADT)");
      }
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("cart-apply-coupon-btn")?.addEventListener("click", async () => {
    const code = document.getElementById("cart-coupon-input")?.value || "";
    await applyCouponCode(code);
  });

  document.getElementById("open-checkout-btn")?.addEventListener("click", () => {
    if (!state.user) {
      showToast("Please sign in or click Demo Buyer before checking out.", "error");
      openModal("auth-dialog");
      return;
    }
    if (state.user.full_name) {
      document.getElementById("chk-full-name").value = state.user.full_name;
    }
    updateCheckoutSummary();
    openModal("checkout-dialog");
  });

  const payMethod = document.getElementById("chk-payment-method");
  const cardWrap = document.getElementById("chk-card-wrap");
  const cardInput = document.getElementById("chk-card-number");
  payMethod?.addEventListener("change", () => {
    const isCard = payMethod.value === "card";
    if (cardWrap) cardWrap.hidden = !isCard;
    if (cardInput) cardInput.required = isCard;
    updateCheckoutSummary();
  });

  document.getElementById("checkout-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const submitBtn = document.getElementById("place-order-btn");
    submitBtn.disabled = true;
    try {
      const method = payMethod.value;
      const payload = {
        payment_method: method,
        card_number: method === "card" ? cardInput.value.trim() : null,
        shipping_address: {
          full_name: document.getElementById("chk-full-name").value.trim(),
          line1: document.getElementById("chk-line1").value.trim(),
          city: document.getElementById("chk-city").value.trim(),
          postal_code: document.getElementById("chk-postal").value.trim(),
        },
      };
      const res = await api.checkout(payload);
      showToast(`Order ${res.order.order_id} placed (${res.receipt.status})!`, "success");
      closeModal("checkout-dialog");
      closeModal("cart-drawer");
      await refreshCart();
      emit("auth:refresh");
      emit("catalog:mutated");
      await refreshOrders();
      openModal("orders-dialog");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      submitBtn.disabled = false;
    }
  });

  document.getElementById("open-orders-btn")?.addEventListener("click", async () => {
    await refreshOrders();
    openModal("orders-dialog");
  });

  document.getElementById("refresh-orders-btn")?.addEventListener("click", refreshOrders);

  on("cart:updated", renderCart);
  on("coupons:updated", renderCartQuickCoupons);
  on("auth:changed", refreshCart);
}
