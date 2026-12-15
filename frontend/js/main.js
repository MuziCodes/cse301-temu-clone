import { initAdminPortal } from "./admin.js";
import { api, getOrCreateSessionId, getStoredToken, setStoredToken } from "./api.js";
import { initCartAndCheckout, refreshCart } from "./cart_checkout.js";
import { initMonitor } from "./monitor.js";
import { initSquadDrops, refreshSquadDrops } from "./squad_drops.js";
import {
  closeModal,
  emit,
  formatCents,
  on,
  openModal,
  setupDialogBehavior,
  setupFormValidationAria,
  showToast,
  state,
} from "./state.js";
import { initStorefront, loadInitialStorefront } from "./storefront.js";
import { initWheel, refreshCouponVault } from "./wheel.js";

function updateUserBadge() {
  const badge = document.getElementById("user-badge");
  const authBtn = document.getElementById("open-auth-btn");
  const logoutBtn = document.getElementById("logout-btn");

  if (state.user) {
    const roleLabel = state.user.role === "admin" ? "Admin" : `Wallet ${formatCents(state.user.wallet_cents)}`;
    if (badge) badge.textContent = `${state.user.full_name} (${roleLabel})`;
    if (authBtn) authBtn.hidden = true;
    if (logoutBtn) logoutBtn.hidden = false;
  } else {
    if (badge) badge.textContent = "Guest Session";
    if (authBtn) authBtn.hidden = false;
    if (logoutBtn) logoutBtn.hidden = true;
  }
}

async function applyAuthResult(res) {
  setStoredToken(res.token);
  state.user = res.user;
  updateUserBadge();
  await Promise.all([refreshCart(), refreshCouponVault()]);
  emit("auth:changed", state.user);
}

async function performLogin(email, password) {
  const res = await api.login(email, password);
  await applyAuthResult(res);
  showToast(`Signed in as ${res.user.full_name}`, "success");
}

function initAuthControls() {
  const tabLogin = document.getElementById("auth-tab-login");
  const tabReg = document.getElementById("auth-tab-register");
  const loginForm = document.getElementById("login-form");
  const regForm = document.getElementById("register-form");

  tabLogin?.addEventListener("click", () => {
    tabLogin.setAttribute("aria-pressed", "true");
    tabReg.setAttribute("aria-pressed", "false");
    loginForm.hidden = false;
    regForm.hidden = true;
  });

  tabReg?.addEventListener("click", () => {
    tabReg.setAttribute("aria-pressed", "true");
    tabLogin.setAttribute("aria-pressed", "false");
    regForm.hidden = false;
    loginForm.hidden = true;
  });

  document.getElementById("open-auth-btn")?.addEventListener("click", () => {
    openModal("auth-dialog");
  });

  document.getElementById("demo-buyer-btn")?.addEventListener("click", async () => {
    try {
      await performLogin("buyer@temu-demo.local", "Buyer123!");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("demo-admin-btn")?.addEventListener("click", async () => {
    try {
      await performLogin("admin@temu-demo.local", "Admin123!");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("logout-btn")?.addEventListener("click", async () => {
    try {
      await api.logout();
    } catch {
      // Clear local session regardless
    }
    setStoredToken("");
    state.user = null;
    updateUserBadge();
    await Promise.all([refreshCart(), refreshCouponVault()]);
    emit("auth:changed", null);
    showToast("Signed out cleanly.");
  });

  loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!loginForm.checkValidity()) {
      loginForm.reportValidity();
      return;
    }
    try {
      await performLogin(
        document.getElementById("login-email").value.trim(),
        document.getElementById("login-password").value
      );
      closeModal("auth-dialog");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  regForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!regForm.checkValidity()) {
      regForm.reportValidity();
      return;
    }
    try {
      const res = await api.register(
        document.getElementById("reg-email").value.trim(),
        document.getElementById("reg-name").value.trim(),
        document.getElementById("reg-password").value
      );
      await applyAuthResult(res);
      closeModal("auth-dialog");
      showToast(`Welcome, ${res.user.full_name}!`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  on("auth:refresh", async () => {
    if (!getStoredToken()) return;
    try {
      const me = await api.getMe();
      state.user = me.user;
      updateUserBadge();
    } catch {
      setStoredToken("");
      state.user = null;
      updateUserBadge();
    }
  });
}

async function restoreSession() {
  if (!getStoredToken()) {
    updateUserBadge();
    return;
  }
  try {
    const me = await api.getMe();
    state.user = me.user;
  } catch {
    setStoredToken("");
    state.user = null;
  }
  updateUserBadge();
}

async function bootstrap() {
  getOrCreateSessionId();
  setupDialogBehavior();
  setupFormValidationAria();

  initAuthControls();
  initStorefront();
  initWheel();
  initCartAndCheckout();
  initAdminPortal();
  initMonitor();
  initSquadDrops();

  await restoreSession();
  await Promise.all([
    loadInitialStorefront(),
    refreshCart(),
    refreshCouponVault(),
    refreshSquadDrops(),
  ]);
  if (state.user) {
    emit("auth:changed", state.user);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  bootstrap().catch((err) => {
    showToast(err.message || "Failed to initialize storefront.", "error");
  });
});
