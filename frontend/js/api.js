const SESSION_STORAGE_KEY = "temu_session_id";
const TOKEN_STORAGE_KEY = "temu_auth_token";

function generateSessionId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `sess-${Date.now()}-${Math.floor(Math.random() * 1e9)}`;
}

export function getOrCreateSessionId() {
  let sid = localStorage.getItem(SESSION_STORAGE_KEY);
  if (!sid) {
    sid = generateSessionId();
    localStorage.setItem(SESSION_STORAGE_KEY, sid);
  }
  return sid;
}

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export class ApiError extends Error {
  constructor(message, status = 500, code = "API_ERROR", details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("X-Session-Id", getOrCreateSessionId());
  const token = getStoredToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(path, {
    method: options.method || "GET",
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  const text = await response.text();
  let data = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    const errObj = data && data.error ? data.error : null;
    const message =
      (errObj && errObj.message) ||
      (typeof data.detail === "string" ? data.detail : null) ||
      `Request failed (${response.status})`;
    const code = (errObj && errObj.code) || "HTTP_ERROR";
    const details = errObj ? errObj.details : null;
    throw new ApiError(message, response.status, code, details);
  }
  return data;
}

export const api = {
  // Auth
  login(email, password) {
    return request("/api/auth/login", { method: "POST", body: { email, password } });
  },
  register(email, fullName, password) {
    return request("/api/auth/register", {
      method: "POST",
      body: { email, full_name: fullName, password },
    });
  },
  logout() {
    return request("/api/auth/logout", { method: "POST" });
  },
  getMe() {
    return request("/api/auth/me");
  },

  // Catalog & Recommendations
  getCategoryTree() {
    return request("/api/categories/tree");
  },
  listProducts(filters = {}) {
    const params = new URLSearchParams();
    if (filters.q) params.set("q", filters.q);
    if (filters.category) params.set("category", filters.category);
    if (filters.maxPriceCents != null && filters.maxPriceCents < 10000) {
      params.set("max_price_cents", String(filters.maxPriceCents));
    }
    if (filters.flashOnly) params.set("flash_only", "true");
    if (filters.sort) params.set("sort", filters.sort);
    const qs = params.toString();
    return request(qs ? `/api/products?${qs}` : "/api/products");
  },
  getProductDetail(sku) {
    return request(`/api/products/${encodeURIComponent(sku)}`);
  },
  createReview(sku, rating, comment) {
    return request(`/api/products/${encodeURIComponent(sku)}/reviews`, {
      method: "POST",
      body: { rating, comment },
    });
  },
  getRecommendations(limit = 8) {
    return request(`/api/recommendations?limit=${encodeURIComponent(String(limit))}`);
  },

  // Wishlist
  getWishlist() {
    return request("/api/wishlist");
  },
  addToWishlist(sku) {
    return request(`/api/wishlist/${encodeURIComponent(sku)}`, { method: "POST" });
  },
  removeFromWishlist(sku) {
    return request(`/api/wishlist/${encodeURIComponent(sku)}`, { method: "DELETE" });
  },

  // Cart & Lab 8 Undo/Redo
  getCart() {
    return request("/api/cart");
  },
  addCartItem(sku, quantity = 1, variant = "Standard") {
    return request("/api/cart/items", {
      method: "POST",
      body: { sku, quantity, variant },
    });
  },
  updateCartItemQty(sku, quantity, variant) {
    const qs = variant ? `?variant=${encodeURIComponent(variant)}` : "";
    return request(`/api/cart/items/${encodeURIComponent(sku)}${qs}`, {
      method: "PATCH",
      body: { quantity },
    });
  },
  removeCartItem(sku, variant) {
    const qs = variant ? `?variant=${encodeURIComponent(variant)}` : "";
    return request(`/api/cart/items/${encodeURIComponent(sku)}${qs}`, {
      method: "DELETE",
    });
  },
  undoCart() {
    return request("/api/cart/undo", { method: "POST" });
  },
  redoCart() {
    return request("/api/cart/redo", { method: "POST" });
  },
  applyCoupon(code) {
    return request("/api/cart/apply-coupon", {
      method: "POST",
      body: { code },
    });
  },

  // Coupons & Spin-the-Wheel
  getCouponVault() {
    return request("/api/coupons/vault");
  },
  spinWheel() {
    return request("/api/coupons/spin", { method: "POST" });
  },

  // Checkout & Orders
  checkout(payload) {
    return request("/api/orders/checkout", { method: "POST", body: payload });
  },
  listOrders() {
    return request("/api/orders");
  },

  // Admin
  createAdminProduct(payload) {
    return request("/api/admin/products", { method: "POST", body: payload });
  },
  updateAdminProduct(sku, payload) {
    return request(`/api/admin/products/${encodeURIComponent(sku)}`, {
      method: "PATCH",
      body: payload,
    });
  },
  deleteAdminProduct(sku) {
    return request(`/api/admin/products/${encodeURIComponent(sku)}`, {
      method: "DELETE",
    });
  },
  listAdminOrders() {
    return request("/api/admin/orders");
  },
  advanceAdminOrder(orderId) {
    return request(`/api/admin/orders/${encodeURIComponent(orderId)}/advance`, {
      method: "POST",
    });
  },

  // Group-Buy Factory Drops ("Squad Deals" Signature Twist)
  listSquadDrops() {
    return request("/api/squad-drops");
  },
  getSquadDrop(dropId) {
    return request(`/api/squad-drops/${encodeURIComponent(dropId)}`);
  },
  createSquadDrop(sku, maxSlots = 10) {
    return request("/api/squad-drops", {
      method: "POST",
      body: { sku, max_slots: maxSlots },
    });
  },
  joinSquadDrop(dropId) {
    return request(`/api/squad-drops/${encodeURIComponent(dropId)}/join`, {
      method: "POST",
    });
  },
  simulateSquadWave(dropId, count = 3, delaySeconds = 0.45) {
    return request(`/api/squad-drops/${encodeURIComponent(dropId)}/simulate-wave`, {
      method: "POST",
      body: { count, delay_seconds: delaySeconds, sync: false },
    });
  },
  claimSquadToCart(dropId, quantity = 1) {
    return request(`/api/squad-drops/${encodeURIComponent(dropId)}/claim-to-cart`, {
      method: "POST",
      body: { quantity },
    });
  },

  // Diagnostics (SCD Monitor)
  getDiagnosticsOverview() {
    return request("/api/diagnostics/overview");
  },
  runFaultDemo(failAtIndex) {
    return request("/api/diagnostics/fault-recovery-demo", {
      method: "POST",
      body: { fail_at_index: failAtIndex },
    });
  },
  runConcurrencyBenchmark() {
    return request("/api/diagnostics/concurrency-benchmark", { method: "POST" });
  },
};
