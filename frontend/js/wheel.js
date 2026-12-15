import { api } from "./api.js";
import { clearNode, el, emit, on, openModal, showToast, state } from "./state.js";

const SLICE_COLORS = [
  "#FB7701",
  "#1F2430",
  "#E52E2E",
  "#0D7A3F",
  "#E06500",
  "#334155",
];

let currentAngle = 0;
let isSpinning = false;

export function drawWheel(angleRad = currentAngle) {
  const canvas = document.getElementById("wheel-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const coupons = state.wheelCoupons.length > 0
    ? state.wheelCoupons
    : [
        { code: "TEMU10", label: "10% OFF" },
        { code: "FLASH20", label: "20% OFF" },
        { code: "MEGA30", label: "30% OFF" },
        { code: "FACTORY15", label: "$5 OFF" },
        { code: "WELCOME25", label: "$8 OFF" },
        { code: "FREESHIP", label: "Free Ship" },
      ];

  const cx = canvas.width / 2;
  const cy = canvas.height / 2;
  const radius = Math.min(cx, cy) - 8;
  const sliceArc = (Math.PI * 2) / coupons.length;

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  coupons.forEach((coupon, idx) => {
    const start = angleRad + idx * sliceArc;
    const end = start + sliceArc;

    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, radius, start, end);
    ctx.closePath();
    ctx.fillStyle = SLICE_COLORS[idx % SLICE_COLORS.length];
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "#FFFFFF";
    ctx.stroke();

    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(start + sliceArc / 2);
    ctx.textAlign = "right";
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "700 12px system-ui, sans-serif";
    ctx.fillText(coupon.code, radius - 14, -2);
    ctx.font = "500 10px system-ui, sans-serif";
    ctx.fillText(coupon.label, radius - 14, 12);
    ctx.restore();
  });

  // Outer rim & hub
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, Math.PI * 2);
  ctx.lineWidth = 6;
  ctx.strokeStyle = "#1A1A1A";
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(cx, cy, 24, 0, Math.PI * 2);
  ctx.fillStyle = "#FFFFFF";
  ctx.fill();
  ctx.lineWidth = 4;
  ctx.strokeStyle = "#FB7701";
  ctx.stroke();
}

function renderUserCoupons() {
  const wrap = document.getElementById("user-coupons-list");
  if (!wrap) return;
  clearNode(wrap);

  if (!state.user) {
    wrap.appendChild(el("span", { className: "form-hint", text: "Sign in to save spun coupons to your vault." }));
    return;
  }

  if (state.userCoupons.length === 0) {
    wrap.appendChild(el("span", { className: "form-hint", text: "No coupons won yet — spin the wheel!" }));
    return;
  }

  for (const coupon of state.userCoupons) {
    wrap.appendChild(
      el("span", {
        className: `status-chip ${coupon.used ? "" : "orange"}`,
        text: `${coupon.code} (${coupon.label})${coupon.used ? " · Used" : ""}`,
      })
    );
  }
}

export async function refreshCouponVault() {
  try {
    const data = await api.getCouponVault();
    state.wheelCoupons = data.wheel_coupons || [];
    state.userCoupons = data.user_coupons || [];
    drawWheel(currentAngle);
    renderUserCoupons();
    emit("coupons:updated", data);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function animateWheelToSegment(segmentIndex, totalSegments) {
  return new Promise((resolve) => {
    const sliceArc = (Math.PI * 2) / totalSegments;
    // Pointer is at -Math.PI / 2 (12 o'clock)
    const targetCenter = -Math.PI / 2 - (segmentIndex + 0.5) * sliceArc;
    const baseTurns = 5 * Math.PI * 2;
    const startAngle = currentAngle;
    const normalizedDelta = ((targetCenter - startAngle) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2);
    const targetAngle = startAngle + baseTurns + normalizedDelta;

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduceMotion) {
      currentAngle = targetAngle;
      drawWheel(currentAngle);
      resolve();
      return;
    }

    const duration = 2200;
    const startTime = performance.now();
    const step = (now) => {
      const t = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      currentAngle = startAngle + (targetAngle - startAngle) * eased;
      drawWheel(currentAngle);
      if (t < 1) {
        requestAnimationFrame(step);
      } else {
        resolve();
      }
    };
    requestAnimationFrame(step);
  });
}

export function initWheel() {
  const openWheelHandler = async () => {
    await refreshCouponVault();
    openModal("wheel-dialog");
  };

  document.getElementById("open-wheel-btn")?.addEventListener("click", openWheelHandler);
  document.getElementById("hero-spin-btn")?.addEventListener("click", openWheelHandler);

  const spinBtn = document.getElementById("spin-wheel-btn");
  const applyWonBtn = document.getElementById("apply-won-coupon-btn");
  const banner = document.getElementById("wheel-result-banner");

  spinBtn?.addEventListener("click", async () => {
    if (isSpinning) return;
    if (!state.user) {
      showToast("Please sign in or click Demo Buyer to spin the prize wheel.", "error");
      return;
    }

    isSpinning = true;
    spinBtn.disabled = true;
    applyWonBtn.disabled = true;
    if (banner) banner.textContent = "Spinning wheel via server CSPRNG...";

    try {
      const result = await api.spinWheel();
      const total = Math.max(1, state.wheelCoupons.length || 6);
      await animateWheelToSegment(result.segment_index, total);

      state.lastWonCoupon = result.won_coupon;
      state.userCoupons = result.user_coupons || [];
      renderUserCoupons();
      emit("coupons:updated", result);

      if (banner) {
        clearNode(banner);
        banner.appendChild(
          el(
            "div",
            {},
            el("strong", { text: `Congratulations! You won ${result.won_coupon.code}` }),
            el("div", { className: "form-hint", text: result.won_coupon.label })
          )
        );
      }
      applyWonBtn.disabled = false;
      showToast(`Won coupon ${result.won_coupon.code}!`, "success");
    } catch (err) {
      if (banner) banner.textContent = err.message;
      showToast(err.message, "error");
    } finally {
      isSpinning = false;
      spinBtn.disabled = false;
    }
  });

  applyWonBtn?.addEventListener("click", async () => {
    if (!state.lastWonCoupon) return;
    try {
      const cartData = await api.applyCoupon(state.lastWonCoupon.code);
      state.cart = cartData;
      emit("cart:updated", cartData);
      showToast(`Applied ${state.lastWonCoupon.code} to your cart!`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  on("auth:changed", () => {
    refreshCouponVault();
  });
}
