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

let countdownTimer = null;
let selectedVariant = "Standard";
let selectedQty = 1;

function createHeartSvg(filled = false) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("width", "16");
  svg.setAttribute("height", "16");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", filled ? "currentColor" : "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(ns, "path");
  path.setAttribute(
    "d",
    "M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"
  );
  svg.appendChild(path);
  return svg;
}

function buildProductCard(product) {
  const inWishlist = state.wishlistSkus.has(product.sku);
  const wishBtn = el("button", {
    type: "button",
    className: "product-wish-btn",
    "aria-label": inWishlist ? `Remove ${product.title} from wishlist` : `Save ${product.title} to wishlist`,
    "aria-pressed": inWishlist ? "true" : "false",
    onClick: async (event) => {
      event.stopPropagation();
      await toggleWishlist(product.sku);
    },
  });
  wishBtn.appendChild(createHeartSvg(inWishlist));

  const media = el(
    "div",
    {
      className: "product-media",
      onClick: () => openProductDetail(product.sku),
    },
    el("img", {
      src: product.image_path || "/assets/products/electronics.svg",
      alt: product.title,
      loading: "lazy",
    }),
    product.is_flash_deal
      ? el("span", { className: "status-chip flash product-badge-tl", text: "Lightning Deal" })
      : null,
    wishBtn
  );

  const titleBtn = el("button", {
    type: "button",
    className: "product-title-btn",
    text: product.title,
    onClick: () => openProductDetail(product.sku),
  });

  const metaRow = el(
    "div",
    { className: "product-meta tabular" },
    el("span", { text: `★ ${Number(product.rating).toFixed(1)}` }),
    el("span", { text: `${Number(product.sold_count).toLocaleString()} sold` })
  );

  const priceRow = el(
    "div",
    { className: "product-price-row tabular" },
    el("span", { className: "price-now", text: formatCents(product.effective_cents) }),
    product.original_cents > product.effective_cents
      ? el("span", { className: "price-was", text: formatCents(product.original_cents) })
      : null,
    product.discount_percent > 0
      ? el("span", { className: "price-off", text: `-${product.discount_percent}%` })
      : null
  );

  const defaultVariant = Array.isArray(product.variants) && product.variants.length > 0
    ? product.variants[0]
    : "Standard";

  const addBtn = el("button", {
    type: "button",
    className: "btn btn-primary btn-sm",
    text: product.stock > 0 ? "+ Cart" : "Out of Stock",
    disabled: product.stock <= 0,
    onClick: async () => {
      try {
        const cartData = await api.addCartItem(product.sku, 1, defaultVariant);
        state.cart = cartData;
        emit("cart:updated", cartData);
        showToast(`Added ${product.title} (${defaultVariant}) to cart`, "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    },
  });

  const footerRow = el(
    "div",
    { className: "product-footer-row" },
    el("span", { className: "factory-tag", text: "Factory Direct" }),
    addBtn
  );

  return el(
    "article",
    { className: "product-card", dataset: { sku: product.sku } },
    media,
    el("div", { className: "product-body" }, titleBtn, metaRow, priceRow, footerRow)
  );
}

export function renderCatalog() {
  const grid = document.getElementById("catalog-grid");
  const countChip = document.getElementById("catalog-count-chip");
  if (!grid) return;
  clearNode(grid);

  if (countChip) {
    countChip.textContent = `${state.catalog.length} products`;
  }

  if (state.catalog.length === 0) {
    grid.appendChild(
      el(
        "div",
        { className: "empty-state", style: "grid-column: 1 / -1;" },
        el("p", { text: "No products matched your current search or filters." })
      )
    );
    return;
  }

  const frag = document.createDocumentFragment();
  for (const prod of state.catalog) {
    frag.appendChild(buildProductCard(prod));
  }
  grid.appendChild(frag);
}

export function renderLightningDeals() {
  const strip = document.getElementById("lightning-strip");
  if (!strip) return;
  clearNode(strip);
  const frag = document.createDocumentFragment();
  for (const prod of state.flashDeals) {
    frag.appendChild(buildProductCard(prod));
  }
  strip.appendChild(frag);
}

export function renderRecommendations() {
  const strip = document.getElementById("recommended-strip");
  const badge = document.getElementById("rec-matrix-badge");
  if (!strip) return;
  clearNode(strip);

  if (badge && state.matrixStats) {
    const mode = state.matrixStats.cold_start ? "Top-Rated Fallback" : "SparseMatrix Cosine CF";
    badge.textContent = `${mode} · ${state.matrixStats.non_zero_count} ratings`;
  }

  const frag = document.createDocumentFragment();
  for (const prod of state.recommendations) {
    frag.appendChild(buildProductCard(prod));
  }
  strip.appendChild(frag);
}

export function renderCategoryPills() {
  const wrap = document.getElementById("category-pills");
  if (!wrap) return;
  clearNode(wrap);

  const makePill = (slug, label) =>
    el("button", {
      type: "button",
      className: "pill",
      "aria-pressed": state.filters.category === slug ? "true" : "false",
      text: label,
      onClick: async () => {
        state.filters.category = slug;
        renderCategoryPills();
        await refreshCatalog();
      },
    });

  wrap.appendChild(makePill("", "All Categories"));
  for (const rootCat of state.categories) {
    wrap.appendChild(makePill(rootCat.slug, rootCat.name));
  }
}

export async function refreshCatalog() {
  const data = await api.listProducts(state.filters);
  state.catalog = data.items || [];
  renderCatalog();
}

export async function refreshRecommendations() {
  const data = await api.getRecommendations(8);
  state.recommendations = data.items || [];
  state.matrixStats = data.matrix_stats || null;
  renderRecommendations();
}

export async function refreshWishlist() {
  if (!state.user) {
    state.wishlistSkus = new Set();
    state.wishlistItems = [];
    renderCatalog();
    renderLightningDeals();
    renderRecommendations();
    return;
  }
  const data = await api.getWishlist();
  state.wishlistSkus = new Set(data.skus || []);
  state.wishlistItems = data.items || [];
  renderCatalog();
  renderLightningDeals();
  renderRecommendations();
  renderWishlistDialog();
}

function renderWishlistDialog() {
  const container = document.getElementById("wishlist-list");
  if (!container) return;
  clearNode(container);

  if (!state.user) {
    container.appendChild(
      el("div", { className: "empty-state", text: "Sign in or click Demo Buyer to view your saved wishlist." })
    );
    return;
  }

  if (state.wishlistItems.length === 0) {
    container.appendChild(
      el("div", { className: "empty-state", text: "Your wishlist is currently empty. Tap the heart on any item to save it." })
    );
    return;
  }

  const grid = el("div", { className: "catalog-grid" });
  for (const item of state.wishlistItems) {
    grid.appendChild(buildProductCard(item));
  }
  container.appendChild(grid);
}

async function toggleWishlist(sku) {
  if (!state.user) {
    showToast("Please sign in or click Demo Buyer to save items to your wishlist.", "error");
    return;
  }
  try {
    if (state.wishlistSkus.has(sku)) {
      await api.removeFromWishlist(sku);
      showToast("Removed from wishlist");
    } else {
      await api.addToWishlist(sku);
      showToast("Saved to wishlist", "success");
    }
    await refreshWishlist();
    if (state.activeProduct && state.activeProduct.sku === sku) {
      updatePdWishlistButton();
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

function updatePdWishlistButton() {
  const btn = document.getElementById("pd-wishlist-btn");
  if (!btn || !state.activeProduct) return;
  const saved = state.wishlistSkus.has(state.activeProduct.sku);
  btn.textContent = saved ? "Saved in Wishlist" : "Save to Wishlist";
}

function renderReviewsList(reviews) {
  const list = document.getElementById("pd-reviews-list");
  if (!list) return;
  clearNode(list);
  if (!reviews || reviews.length === 0) {
    list.appendChild(el("div", { className: "empty-state", text: "No reviews yet. Be the first verified buyer to review this product!" }));
    return;
  }
  for (const rev of reviews) {
    list.appendChild(
      el(
        "article",
        { className: "review-card" },
        el(
          "div",
          { style: "display:flex; justify-content:space-between; gap:8px; margin-bottom:4px;" },
          el("strong", { text: rev.author_name || "Buyer" }),
          el("span", { className: "status-chip orange tabular", text: `${rev.rating} / 5 ★` })
        ),
        el("p", { style: "margin:0; font-size:0.875rem;", text: rev.comment })
      )
    );
  }
}

export async function openProductDetail(sku) {
  try {
    const data = await api.getProductDetail(sku);
    const prod = data.product;
    state.activeProduct = prod;
    selectedQty = 1;
    selectedVariant = Array.isArray(prod.variants) && prod.variants.length > 0 ? prod.variants[0] : "Standard";

    document.getElementById("pd-title").textContent = prod.title;
    const img = document.getElementById("pd-image");
    img.src = prod.image_path || "/assets/products/electronics.svg";
    img.alt = prod.title;

    const badges = document.getElementById("pd-badges");
    clearNode(badges);
    badges.appendChild(el("span", { className: "status-chip factory", text: prod.category_slug }));
    if (prod.is_flash_deal) {
      badges.appendChild(el("span", { className: "status-chip flash", text: "Lightning Deal" }));
    }
    badges.appendChild(el("span", { className: "status-chip tabular", text: `★ ${Number(prod.rating).toFixed(1)} · ${prod.sold_count} sold` }));

    document.getElementById("pd-manufacturer").textContent = `Direct from ${prod.manufacturer} (${prod.sku})`;

    const priceRow = document.getElementById("pd-price-row");
    clearNode(priceRow);
    priceRow.appendChild(el("span", { className: "price-now", text: formatCents(prod.effective_cents) }));
    if (prod.original_cents > prod.effective_cents) {
      priceRow.appendChild(el("span", { className: "price-was", text: formatCents(prod.original_cents) }));
    }
    if (prod.discount_percent > 0) {
      priceRow.appendChild(el("span", { className: "price-off", text: `-${prod.discount_percent}%` }));
    }

    document.getElementById("pd-description").textContent = prod.description;
    document.getElementById("pd-stock-line").textContent = `In Stock: ${prod.stock} units ready to ship`;
    document.getElementById("pd-qty-value").textContent = String(selectedQty);

    const variantsWrap = document.getElementById("pd-variants");
    clearNode(variantsWrap);
    const variants = Array.isArray(prod.variants) && prod.variants.length > 0 ? prod.variants : ["Standard"];
    const renderVariantButtons = () => {
      clearNode(variantsWrap);
      for (const variant of variants) {
        variantsWrap.appendChild(
          el("button", {
            type: "button",
            className: "pill",
            "aria-pressed": selectedVariant === variant ? "true" : "false",
            text: variant,
            onClick: () => {
              selectedVariant = variant;
              renderVariantButtons();
            },
          })
        );
      }
    };
    renderVariantButtons();

    const addBtn = document.getElementById("pd-add-cart-btn");
    addBtn.disabled = prod.stock <= 0;
    addBtn.textContent = prod.stock > 0 ? "Add to Cart" : "Out of Stock";

    updatePdWishlistButton();
    renderReviewsList(data.reviews || []);
    openModal("product-dialog");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function startLightningCountdown() {
  const elNode = document.getElementById("lightning-countdown");
  if (!elNode) return;
  if (countdownTimer) clearInterval(countdownTimer);

  const updateTick = () => {
    const nowSec = Math.floor(Date.now() / 1000);
    const maxExpire = state.flashDeals.reduce((acc, item) => Math.max(acc, Number(item.expires_epoch || 0)), 0);
    let remaining = maxExpire > nowSec ? maxExpire - nowSec : 17999;
    remaining = remaining % 86400;
    const hrs = String(Math.floor(remaining / 3600)).padStart(2, "0");
    const mins = String(Math.floor((remaining % 3600) / 60)).padStart(2, "0");
    const secs = String(remaining % 60).padStart(2, "0");
    elNode.textContent = `${hrs}:${mins}:${secs}`;
  };
  updateTick();
  countdownTimer = setInterval(updateTick, 1000);
}

export async function loadInitialStorefront() {
  const [catData, allData, flashData] = await Promise.all([
    api.getCategoryTree(),
    api.listProducts(state.filters),
    api.listProducts({ flashOnly: true, sort: "discount" }),
  ]);
  state.categories = catData.tree || [];
  state.catalog = allData.items || [];
  state.flashDeals = flashData.items || [];

  renderCategoryPills();
  renderLightningDeals();
  renderCatalog();
  startLightningCountdown();
  await refreshRecommendations();
}

export function initStorefront() {
  const searchForm = document.getElementById("search-form");
  const searchInput = document.getElementById("search-input");
  const priceRange = document.getElementById("max-price-range");
  const priceLabel = document.getElementById("max-price-label");
  const flashToggle = document.getElementById("flash-only-toggle");
  const sortSelect = document.getElementById("sort-select");

  let searchDebounce = null;
  searchInput?.addEventListener("input", () => {
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(async () => {
      state.filters.q = searchInput.value.trim();
      await refreshCatalog();
    }, 200);
  });

  searchForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    state.filters.q = searchInput.value.trim();
    await refreshCatalog();
  });

  priceRange?.addEventListener("input", () => {
    const val = Number(priceRange.value);
    if (priceLabel) {
      priceLabel.textContent = val >= 10000 ? "All ($100+)" : `Up to ${formatCents(val)}`;
    }
  });

  priceRange?.addEventListener("change", async () => {
    state.filters.maxPriceCents = Number(priceRange.value);
    await refreshCatalog();
  });

  flashToggle?.addEventListener("change", async () => {
    state.filters.flashOnly = Boolean(flashToggle.checked);
    await refreshCatalog();
  });

  sortSelect?.addEventListener("change", async () => {
    state.filters.sort = sortSelect.value;
    await refreshCatalog();
  });

  document.getElementById("open-wishlist-btn")?.addEventListener("click", async () => {
    await refreshWishlist();
    openModal("wishlist-dialog");
  });

  document.getElementById("pd-qty-minus")?.addEventListener("click", () => {
    if (selectedQty > 1) {
      selectedQty -= 1;
      document.getElementById("pd-qty-value").textContent = String(selectedQty);
    }
  });

  document.getElementById("pd-qty-plus")?.addEventListener("click", () => {
    const maxStock = state.activeProduct ? Math.max(1, state.activeProduct.stock) : 99;
    if (selectedQty < maxStock) {
      selectedQty += 1;
      document.getElementById("pd-qty-value").textContent = String(selectedQty);
    }
  });

  document.getElementById("pd-add-cart-btn")?.addEventListener("click", async () => {
    if (!state.activeProduct) return;
    try {
      const cartData = await api.addCartItem(state.activeProduct.sku, selectedQty, selectedVariant);
      state.cart = cartData;
      emit("cart:updated", cartData);
      showToast(`Added ${selectedQty}x ${state.activeProduct.title} to cart`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("pd-wishlist-btn")?.addEventListener("click", async () => {
    if (!state.activeProduct) return;
    await toggleWishlist(state.activeProduct.sku);
  });

  document.getElementById("pd-review-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.activeProduct) return;
    if (!state.user) {
      showToast("Please sign in or click Demo Buyer before posting a review.", "error");
      return;
    }
    const form = event.currentTarget;
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }
    const rating = Number(document.getElementById("pd-review-rating").value);
    const comment = document.getElementById("pd-review-comment").value.trim();
    try {
      await api.createReview(state.activeProduct.sku, rating, comment);
      document.getElementById("pd-review-comment").value = "";
      const refreshed = await api.getProductDetail(state.activeProduct.sku);
      renderReviewsList(refreshed.reviews || []);
      await refreshCatalog();
      await refreshRecommendations();
      showToast("Review published! SparseMatrix CF updated.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  on("auth:changed", async () => {
    await refreshWishlist();
    await refreshRecommendations();
  });

  on("catalog:mutated", async () => {
    await loadInitialStorefront();
  });
}
