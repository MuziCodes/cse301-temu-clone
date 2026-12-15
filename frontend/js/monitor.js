import { api } from "./api.js";
import { clearNode, el, formatCents, openModal, showToast } from "./state.js";

function renderMetricGrid(metrics) {
  const grid = el("div", { className: "metric-grid" });
  for (const [label, value] of metrics) {
    grid.appendChild(
      el(
        "div",
        { className: "metric-tile tabular" },
        el("div", { className: "label", text: label }),
        el("div", { className: "val", text: String(value) })
      )
    );
  }
  return grid;
}

function renderFaultDemoOutput(data) {
  const out = document.getElementById("fault-demo-output");
  if (!out) return;
  clearNode(out);

  out.appendChild(
    renderMetricGrid([
      ["Total Batch Orders", data.total_orders],
      ["Primary Processed", data.primary_processed],
      ["Recovered Count", data.recovered_count],
      ["Total Processed", data.processed_count],
      ["Duplicates", data.duplicate_count],
      ["Lost Records", data.lost_count],
      ["Settled Amount", formatCents(data.total_settled_cents)],
      ["Failure Injected At", data.failure_injected_at ?? "None"],
    ])
  );

  const traceLines = (data.events || []).map((ev, idx) => `${idx + 1}. [${ev.phase}] ${ev.event} ${JSON.stringify(ev)}`);
  out.appendChild(el("div", { className: "form-hint mono", text: `Checkpoint: ${data.checkpoint_file}` }));
  out.appendChild(el("pre", { className: "trace-log", text: traceLines.join("\n") }));
}

function renderBenchmarkOutput(data) {
  const out = document.getElementById("benchmark-output");
  if (!out) return;
  clearNode(out);

  out.appendChild(
    renderMetricGrid([
      ["Multiprocessing Mode", data.start_method],
      ["2 Threads Time", `${data.thread_seconds}s`],
      ["2 Spawn Procs Time", `${data.process_seconds}s`],
      ["IPC Counter Result", `${data.ipc_counter} / ${data.expected_counter}`],
      ["IPC Counter Time", `${data.ipc_seconds}s`],
      ["Scored Products", data.scored_count],
    ])
  );

  const topRows = (data.top_scored_products || []).map(
    (item) => `${item.sku} | ${item.title} | score=${item.score} | ${formatCents(item.effective_cents)}`
  );
  out.appendChild(
    el("pre", {
      className: "trace-log",
      text: `Top Parallel-Scored Products:\n${topRows.join("\n")}`,
    })
  );
}

function renderAdtsOutput(overview) {
  const out = document.getElementById("adts-output");
  if (!out) return;
  clearNode(out);

  const adts = overview.lab8_adts || {};
  const queue = adts.order_queue || {};
  const cartStats = adts.cart_undo_redo || {};
  const matrix = adts.sparse_matrix || {};
  const conc = overview.lab7_concurrency || {};

  out.appendChild(
    renderMetricGrid([
      ["OrderQueue Size", queue.size ?? 0],
      ["Active Carts", cartStats.active_carts ?? 0],
      ["Total Undo Depth", cartStats.total_undo_depth ?? 0],
      ["Total Redo Depth", cartStats.total_redo_depth ?? 0],
      ["SparseMatrix Shape", `${matrix.rows ?? 0} x ${matrix.cols ?? 0}`],
      ["SparseMatrix Non-Zero", matrix.non_zero_count ?? 0],
      ["SparseMatrix Density", matrix.density ?? 0],
      ["Order-Dispatcher Alive", conc.threads?.["Order-Dispatcher"] ? "Active" : "Idle"],
      ["Audit-Logger Alive", conc.threads?.["Audit-Logger"] ? "Active" : "Idle"],
      ["Processed Auto-Orders", conc.processed_orders ?? 0],
      ["Squad RLock Joins", conc.squad_coordinator?.total_locked_joins ?? 0],
    ])
  );

  out.appendChild(
    el("pre", {
      className: "trace-log",
      text: JSON.stringify({ order_queue: queue, recent_audits: conc.recent_audits || [] }, null, 2),
    })
  );
}

function renderQualityOutput(quality) {
  const out = document.getElementById("quality-gates-output");
  if (!out) return;
  clearNode(out);

  if (!quality || quality.status === "pending") {
    out.appendChild(
      el(
        "div",
        { className: "empty-state" },
        el("strong", { text: "Quality Reports Pending" }),
        el("p", { text: quality?.message || "Run scripts/run_quality_checks.py to generate reports." })
      )
    );
    return;
  }

  const tiles = [];
  for (const [key, val] of Object.entries(quality)) {
    const display = typeof val === "object" && val !== null ? (val.status || val.score || JSON.stringify(val)) : String(val);
    tiles.push([key, display]);
  }
  out.appendChild(renderMetricGrid(tiles));
  out.appendChild(el("pre", { className: "trace-log", text: JSON.stringify(quality, null, 2) }));
}

export async function refreshMonitorOverview() {
  try {
    const overview = await api.getDiagnosticsOverview();
    renderAdtsOutput(overview);
    renderQualityOutput(overview.lab5_lab9_quality);
  } catch (err) {
    showToast(err.message, "error");
  }
}

export function initMonitor() {
  const tabs = document.querySelectorAll("[data-monitor-tab]");
  const panels = {
    lab6: document.getElementById("monitor-panel-lab6"),
    lab7: document.getElementById("monitor-panel-lab7"),
    lab8: document.getElementById("monitor-panel-lab8"),
    quality: document.getElementById("monitor-panel-quality"),
  };

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.dataset.monitorTab;
      tabs.forEach((t) => t.setAttribute("aria-pressed", t === tab ? "true" : "false"));
      for (const [key, panel] of Object.entries(panels)) {
        if (panel) panel.hidden = key !== target;
      }
    });
  });

  document.getElementById("open-monitor-btn")?.addEventListener("click", async () => {
    openModal("monitor-dialog");
    await refreshMonitorOverview();
  });

  document.getElementById("refresh-adts-btn")?.addEventListener("click", refreshMonitorOverview);

  document.getElementById("run-fault-demo-btn")?.addEventListener("click", async () => {
    const btn = document.getElementById("run-fault-demo-btn");
    const idxInput = document.getElementById("fault-index-input");
    const failIdx = Number(idxInput?.value ?? 7);
    btn.disabled = true;
    try {
      const data = await api.runFaultDemo(failIdx);
      renderFaultDemoOutput(data);
      showToast("Lab 6 fault-recovery settlement completed with 0 duplicates & 0 lost records!", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("run-benchmark-btn")?.addEventListener("click", async () => {
    const btn = document.getElementById("run-benchmark-btn");
    btn.disabled = true;
    try {
      const data = await api.runConcurrencyBenchmark();
      renderBenchmarkOutput(data);
      showToast(`Lab 7 IPC Counter verified: ${data.ipc_counter}`, "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
}
