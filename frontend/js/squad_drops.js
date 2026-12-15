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

let wavePollTimer = null;

function stopWavePolling() {
  if (wavePollTimer !== null) {
    clearInterval(wavePollTimer);
    wavePollTimer = null;
  }
}

function getActiveDrop() {
  if (!Array.isArray(state.squadDrops) || state.squadDrops.length === 0) {
    return null;
  }
  const found = state.squadDrops.find((d) => d.drop_id === state.activeSquadDropId);
  if (found) return found;
  state.activeSquadDropId = state.squadDrops[0].drop_id;
  return state.squadDrops[0];
}

function buildProgressBar(drop) {
  const pct = Math.round((drop.member_count / Math.max(1, drop.max_slots)) * 100);
  const progress = el("progress", {
    className: drop.unlocked_discount_pct >= 40 ? "squad-progress wholesale" : "squad-progress",
    max: String(drop.max_slots),
    value: String(drop.member_count),
    "aria-label": `${drop.title} squad progress: ${drop.member_count} of ${drop.max_slots} buyers (${pct}%)`,
  });
  return progress;
}

function buildSquadStripCard(drop) {
  const tierChipText =
    drop.unlocked_discount_pct > 0
      ? `-${drop.unlocked_discount_pct}% ${drop.unlocked_tier_label}`
      : "Forming Squad (3+ = -15%)";

  const nextHint = drop.next_tier
    ? `${drop.next_tier.needed_members} more buyer${drop.next_tier.needed_members === 1 ? "" : "s"} to unlock -${drop.next_tier.discount_pct}% (${drop.next_tier.label})`
    : "Max 40% Factory Wholesale Unlocked!";

  return el(
    "article",
    { className: "squad-card", dataset: { dropId: drop.drop_id } },
    el(
      "div",
      { className: "squad-card-top" },
      el("img", {
        className: "squad-thumb",
        src: drop.image_path || "/assets/products/electronics.svg",
        alt: drop.title,
        loading: "lazy",
      }),
      el(
        "div",
        { className: "squad-card-head" },
        el("span", {
          className:
            drop.unlocked_discount_pct >= 25
              ? "status-chip factory"
              : "status-chip orange",
          text: tierChipText,
        }),
        el("strong", { className: "squad-card-title", text: drop.title }),
        el("span", { className: "form-hint", text: drop.manufacturer })
      )
    ),
    el(
      "div",
      { className: "squad-progress-meta tabular" },
      el("strong", { text: `${drop.member_count} / ${drop.max_slots} in squad` }),
      el("span", { className: "form-hint", text: drop.viewer_joined ? "You're in!" : `${drop.slots_remaining} left` })
    ),
    buildProgressBar(drop),
    el("div", { className: "squad-next-hint", text: nextHint }),
    el(
      "div",
      { className: "squad-price-footer tabular" },
      el(
        "div",
        { className: "product-price-row" },
        el("span", { className: "price-now", text: formatCents(drop.squad_unit_cents) }),
        drop.base_cents > drop.squad_unit_cents
          ? el("span", { className: "price-was", text: formatCents(drop.base_cents) })
          : null
      ),
      el("button", {
        type: "button",
        className: "btn btn-primary btn-sm",
        text: drop.viewer_joined ? "Open Room" : "Join Squad",
        onClick: () => openSquadRoom(drop.drop_id),
      })
    )
  );
}

export function renderSquadStrip() {
  const strip = document.getElementById("squad-drops-strip");
  const navBadge = document.getElementById("squad-nav-badge");
  const sectionChip = document.getElementById("squad-count-chip");

  const count = (state.squadDrops || []).length;
  if (navBadge) navBadge.textContent = String(count);
  if (sectionChip) sectionChip.textContent = `${count} live factory squads`;

  if (!strip) return;
  clearNode(strip);

  if (count === 0) {
    strip.appendChild(
      el("div", {
        className: "empty-state",
        text: "No active factory squad drops yet. Launch the first squad below!",
      })
    );
    return;
  }

  const frag = document.createDocumentFragment();
  for (const drop of state.squadDrops) {
    frag.appendChild(buildSquadStripCard(drop));
  }
  strip.appendChild(frag);
}

function populateCreateSkuSelect() {
  const sel = document.getElementById("squad-create-sku");
  if (!sel || !Array.isArray(state.catalog) || state.catalog.length === 0) return;
  const current = sel.value;
  clearNode(sel);
  for (const prod of state.catalog) {
    sel.appendChild(
      el("option", {
        value: prod.sku,
        text: `${prod.sku} — ${prod.title} (${formatCents(prod.effective_cents)})`,
      })
    );
  }
  if (current) sel.value = current;
}

export function renderSquadDialog() {
  const selectorWrap = document.getElementById("squad-room-selector");
  const roomWrap = document.getElementById("squad-room-detail");
  populateCreateSkuSelect();

  if (selectorWrap) {
    clearNode(selectorWrap);
    for (const drop of state.squadDrops || []) {
      const active = drop.drop_id === state.activeSquadDropId;
      selectorWrap.appendChild(
        el("button", {
          type: "button",
          className: "pill",
          "aria-pressed": active ? "true" : "false",
          text: `${drop.title.slice(0, 22)} (${drop.member_count}/${drop.max_slots})`,
          onClick: () => {
            state.activeSquadDropId = drop.drop_id;
            renderSquadDialog();
          },
        })
      );
    }
  }

  if (!roomWrap) return;
  clearNode(roomWrap);

  const drop = getActiveDrop();
  if (!drop) {
    roomWrap.appendChild(
      el("div", { className: "empty-state", text: "Select or launch a Squad Drop to enter the live room." })
    );
    return;
  }

  const tiersGrid = el("div", { className: "squad-tiers-grid tabular" });
  for (const tier of drop.tiers || []) {
    tiersGrid.appendChild(
      el(
        "div",
        { className: tier.unlocked ? "squad-tier-box unlocked" : "squad-tier-box" },
        el("div", { className: "squad-tier-label", text: tier.label }),
        el("strong", { text: `-${tier.discount_pct}% (${formatCents(tier.unit_cents)})` }),
        el("span", {
          className: "form-hint",
          text: tier.unlocked ? `Unlocked (${tier.min_members}+ buyers)` : `Needs ${tier.min_members} buyers`,
        })
      )
    );
  }

  const rosterWrap = el("div", { className: "squad-roster" });
  for (const member of drop.members || []) {
    rosterWrap.appendChild(
      el("span", {
        className: member.is_simulated ? "squad-member-chip sim" : "squad-member-chip live",
        text: member.display_name,
      })
    );
  }

  const joinBtn = el("button", {
    type: "button",
    id: "squad-join-btn",
    className: "btn btn-primary",
    disabled: drop.viewer_joined || drop.is_full,
    text: drop.viewer_joined
      ? "Slot Locked In"
      : drop.is_full
        ? "Squad Full"
        : "Join This Squad",
    onClick: async () => {
      try {
        const res = await api.joinSquadDrop(drop.drop_id);
        await refreshSquadDrops(drop.drop_id);
        const pct = res.drop.unlocked_discount_pct;
        showToast(
          pct > 0
            ? `Joined squad! Unlocked -${pct}% (${res.drop.unlocked_tier_label})`
            : "Joined squad! Simulate teammates or invite buyers to unlock tiers.",
          "success"
        );
      } catch (err) {
        showToast(err.message, "error");
      }
    },
  });

  const simBtn = el("button", {
    type: "button",
    id: "squad-sim-wave-btn",
    className: "btn btn-dark",
    disabled: drop.is_full,
    text: drop.is_full
      ? "Max Wholesale Reached"
      : "Simulate 3 Buyers Joining (Lab 7 Thread)",
    onClick: async () => {
      try {
        stopWavePolling();
        const startCount = drop.member_count;
        const targetCount = Math.min(drop.max_slots, startCount + 3);
        const res = await api.simulateSquadWave(drop.drop_id, 3, 0.45);
        showToast(`Lab 7 thread ${res.thread_name} simulating buyers joining...`);

        let ticks = 0;
        wavePollTimer = setInterval(async () => {
          ticks += 1;
          try {
            await refreshSquadDrops(drop.drop_id);
            const cur = getActiveDrop();
            if (!cur || cur.member_count >= targetCount || cur.is_full || ticks >= 12) {
              stopWavePolling();
              if (cur && cur.unlocked_discount_pct > drop.unlocked_discount_pct) {
                showToast(
                  `Squad milestone reached: -${cur.unlocked_discount_pct}% ${cur.unlocked_tier_label}!`,
                  "success"
                );
              }
            }
          } catch {
            stopWavePolling();
          }
        }, 420);
      } catch (err) {
        showToast(err.message, "error");
      }
    },
  });

  const claimBtn = el("button", {
    type: "button",
    id: "squad-claim-cart-btn",
    className: "btn btn-factory",
    disabled: !drop.viewer_joined,
    text: drop.viewer_joined
      ? `Claim Squad Price (${formatCents(drop.squad_unit_cents)}) to Cart`
      : "Join Squad First to Claim Price",
    onClick: async () => {
      try {
        const res = await api.claimSquadToCart(drop.drop_id, 1);
        state.cart = res.cart;
        emit("cart:updated", state.cart);
        closeModal("squad-dialog");
        openModal("cart-drawer");
        showToast(
          `Locked ${drop.title} at ${formatCents(res.claimed_unit_cents)} (-${res.claimed_discount_pct}% squad price)!`,
          "success"
        );
      } catch (err) {
        showToast(err.message, "error");
      }
    },
  });

  const statusLine = drop.next_tier
    ? `Need ${drop.next_tier.needed_members} more buyer(s) for -${drop.next_tier.discount_pct}% ${drop.next_tier.label}.`
    : "Maximum 40% Factory Wholesale discount unlocked for all squad members!";

  roomWrap.appendChild(
    el(
      "div",
      { className: "squad-room-card" },
      el(
        "div",
        { className: "squad-room-header" },
        el("img", {
          className: "squad-room-img",
          src: drop.image_path || "/assets/products/electronics.svg",
          alt: drop.title,
        }),
        el(
          "div",
          { className: "squad-room-info" },
          el(
            "div",
            { className: "promo-perks" },
            el("span", { className: "status-chip factory", text: drop.unlocked_tier_label }),
            el("span", { className: "status-chip orange mono", text: drop.drop_id })
          ),
          el("h3", { style: "margin:6px 0 4px; font-size:1.15rem;", text: drop.title }),
          el("p", { className: "factory-tag", style: "margin:0 0 8px;", text: `${drop.manufacturer} · SKU ${drop.sku}` }),
          el(
            "div",
            { className: "product-price-row tabular" },
            el("span", { className: "price-now", style: "font-size:1.35rem;", text: formatCents(drop.squad_unit_cents) }),
            el("span", { className: "price-was", text: `Standard ${formatCents(drop.base_cents)}` }),
            drop.squad_savings_cents > 0
              ? el("span", {
                  className: "status-chip factory",
                  text: `Extra Squad Savings: -${formatCents(drop.squad_savings_cents)}`,
                })
              : null
          )
        )
      ),
      el(
        "div",
        { className: "squad-progress-meta tabular", style: "margin-top:12px;" },
        el("strong", { text: `Squad Roster: ${drop.member_count} / ${drop.max_slots} slots filled` }),
        el("span", { role: "status", "aria-live": "polite", className: "form-hint", text: statusLine })
      ),
      buildProgressBar(drop),
      tiersGrid,
      el("div", { className: "form-hint", style: "margin:10px 0 4px;", text: "Locked-In Buyers (Thread-Safe Per-Drop RLock)" }),
      rosterWrap,
      el("div", { className: "squad-action-row" }, joinBtn, simBtn, claimBtn)
    )
  );
}

export async function refreshSquadDrops(preferredDropId = null) {
  try {
    const data = await api.listSquadDrops();
    state.squadDrops = data.drops || [];
    if (preferredDropId) {
      state.activeSquadDropId = preferredDropId;
    } else if (!state.activeSquadDropId && state.squadDrops.length > 0) {
      state.activeSquadDropId = state.squadDrops[0].drop_id;
    }
    renderSquadStrip();
    const dialog = document.getElementById("squad-dialog");
    if (dialog && dialog.open) {
      renderSquadDialog();
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

export async function openSquadRoom(dropId = null) {
  await refreshSquadDrops(dropId || state.activeSquadDropId);
  renderSquadDialog();
  openModal("squad-dialog");
}

export function initSquadDrops() {
  document.getElementById("open-squad-btn")?.addEventListener("click", () => {
    openSquadRoom();
  });

  document.getElementById("hero-squad-btn")?.addEventListener("click", () => {
    openSquadRoom();
  });

  document.getElementById("squad-dialog")?.addEventListener("close", () => {
    stopWavePolling();
  });

  document.getElementById("squad-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.user) {
      showToast("Sign in (or click Demo Buyer) to launch a new Factory Squad Drop.", "error");
      return;
    }
    const sku = document.getElementById("squad-create-sku")?.value;
    const maxSlots = Number(document.getElementById("squad-create-slots")?.value || 10);
    if (!sku) return;
    try {
      const res = await api.createSquadDrop(sku, maxSlots);
      await refreshSquadDrops(res.drop.drop_id);
      renderSquadDialog();
      showToast(`Launched live Squad Drop ${res.drop.drop_id}!`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  on("auth:changed", () => {
    refreshSquadDrops();
  });
}
