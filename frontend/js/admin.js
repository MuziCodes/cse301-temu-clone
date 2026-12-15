import { api } from "./api.js";
import {
  clearNode,
  el,
  emit,
  formatCents,
  on,
  openModal,
  showToast,
  state,
} from "./state.js";

let editingSku = null;

function setAdminGuardState() {
  const isAdmin = Boolean(state.user && state.user.role === "admin");
  const guard = document.getElementById("admin-guard-banner");
  const content = document.getElementById("admin-portal-content");
  if (guard) guard.hidden = isAdmin;
  if (content) content.hidden = !isAdmin;
  return isAdmin;
}

function resetProductForm() {
  editingSku = null;
  const form = document.getElementById("admin-product-form");
  if (!form) return;
  form.reset();
  const skuInput = document.getElementById("adm-sku");
  if (skuInput) skuInput.readOnly = false;
}

function populateProductForm(prod) {
  editingSku = prod.sku;
  const skuInput = document.getElementById("adm-sku");
  skuInput.value = prod.sku;
  skuInput.readOnly = true;
  document.getElementById("adm-title").value = prod.title;
  document.getElementById("adm-desc").value = prod.description;
  document.getElementById("adm-category").value = prod.category_slug.split("/")[0];
  document.getElementById("adm-manufacturer").value = prod.manufacturer;
  document.getElementById("adm-orig-cents").value = String(prod.original_cents);
  document.getElementById("adm-base-cents").value = String(prod.base_cents);
  document.getElementById("adm-stock").value = String(prod.stock);
  document.getElementById("adm-flash-pct").value = String(prod.flash_discount_pct || 0);
}

function renderAdminProductsTable(products) {
  const tbody = document.querySelector("#admin-products-table tbody");
  if (!tbody) return;
  clearNode(tbody);

  for (const prod of products) {
    const editBtn = el("button", {
      type: "button",
      className: "btn btn-sm",
      text: "Edit",
      onClick: () => populateProductForm(prod),
    });
    const delBtn = el("button", {
      type: "button",
      className: "btn btn-sm btn-danger",
      text: "Delete",
      onClick: async () => {
        try {
          await api.deleteAdminProduct(prod.sku);
          showToast(`Deleted ${prod.sku}`);
          emit("catalog:mutated");
          await refreshAdminData();
        } catch (err) {
          showToast(err.message, "error");
        }
      },
    });
    tbody.appendChild(
      el(
        "tr",
        {},
        el("td", { className: "mono", text: prod.sku }),
        el("td", { text: prod.title }),
        el("td", { text: prod.category_slug }),
        el("td", { className: "tabular", text: formatCents(prod.effective_cents) }),
        el("td", { className: "tabular", text: String(prod.stock) }),
        el("td", { style: "display:flex; gap:6px;" }, editBtn, delBtn)
      )
    );
  }
}

function renderAdminOrdersTable(orders) {
  const tbody = document.querySelector("#admin-orders-table tbody");
  if (!tbody) return;
  clearNode(tbody);

  if (!orders || orders.length === 0) {
    tbody.appendChild(
      el("tr", {}, el("td", { colspan: "5", text: "No platform orders yet." }))
    );
    return;
  }

  for (const ord of orders) {
    const isTerminal = ord.status === "DELIVERED";
    const advBtn = el("button", {
      type: "button",
      className: "btn btn-sm btn-dark",
      text: isTerminal ? "Delivered" : "Advance Status",
      disabled: isTerminal,
      onClick: async () => {
        try {
          const res = await api.advanceAdminOrder(ord.order_id);
          showToast(`Order ${ord.order_id} -> ${res.order.status}`, "success");
          await refreshAdminData();
        } catch (err) {
          showToast(err.message, "error");
        }
      },
    });

    tbody.appendChild(
      el(
        "tr",
        {},
        el("td", { className: "mono", text: ord.order_id }),
        el("td", {}, el("span", { className: "status-chip orange", text: ord.status })),
        el("td", { text: ord.payment_method.toUpperCase() }),
        el("td", { className: "tabular", text: formatCents(ord.total_cents) }),
        el("td", {}, advBtn)
      )
    );
  }
}

export async function refreshAdminData() {
  if (!setAdminGuardState()) return;
  try {
    const [prodData, ordData] = await Promise.all([
      api.listProducts({ sort: "best_selling" }),
      api.listAdminOrders(),
    ]);
    renderAdminProductsTable(prodData.items || []);
    renderAdminOrdersTable(ordData.orders || []);
  } catch (err) {
    showToast(err.message, "error");
  }
}

export function initAdminPortal() {
  document.getElementById("open-admin-btn")?.addEventListener("click", async () => {
    openModal("admin-dialog");
    await refreshAdminData();
  });

  document.getElementById("admin-quick-login-btn")?.addEventListener("click", () => {
    document.getElementById("demo-admin-btn")?.click();
  });

  document.getElementById("admin-reset-form-btn")?.addEventListener("click", resetProductForm);

  document.getElementById("admin-product-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const flashPct = Number(document.getElementById("adm-flash-pct").value || 0);
    const payload = {
      sku: document.getElementById("adm-sku").value.trim(),
      title: document.getElementById("adm-title").value.trim(),
      description: document.getElementById("adm-desc").value.trim(),
      category_slug: document.getElementById("adm-category").value,
      manufacturer: document.getElementById("adm-manufacturer").value.trim(),
      original_cents: Number(document.getElementById("adm-orig-cents").value),
      base_cents: Number(document.getElementById("adm-base-cents").value),
      stock: Number(document.getElementById("adm-stock").value),
      is_flash_deal: flashPct > 0,
      flash_discount_pct: flashPct,
    };

    try {
      if (editingSku) {
        const updatePayload = { ...payload };
        delete updatePayload.sku;
        await api.updateAdminProduct(editingSku, updatePayload);
        showToast(`Updated ${editingSku}`, "success");
      } else {
        await api.createAdminProduct(payload);
        showToast(`Created ${payload.sku}`, "success");
      }
      resetProductForm();
      emit("catalog:mutated");
      await refreshAdminData();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  on("auth:changed", () => {
    const dialog = document.getElementById("admin-dialog");
    if (dialog && dialog.open) {
      refreshAdminData();
    } else {
      setAdminGuardState();
    }
  });
}
