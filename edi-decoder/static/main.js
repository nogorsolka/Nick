/* ── Tabs ──────────────────────────────────────────────────────────────────── */
const tabs     = document.querySelectorAll(".tab");
const tabPanes = document.querySelectorAll(".tab-content");

tabs.forEach(tab => {
  tab.addEventListener("click", () => {
    tabs.forEach(t => { t.classList.remove("active"); t.setAttribute("aria-selected","false"); });
    tabPanes.forEach(p => p.classList.remove("active"));
    tab.classList.add("active");
    tab.setAttribute("aria-selected", "true");
    document.getElementById(`tab-${tab.dataset.tab}`).classList.add("active");
    if (tab.dataset.tab === "sample") loadSamples();
  });
});

/* ── File upload ───────────────────────────────────────────────────────────── */
const dropZone  = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const fileName  = document.getElementById("file-name");
let uploadedFile = null;

fileInput.addEventListener("change", () => {
  uploadedFile = fileInput.files[0] || null;
  fileName.textContent = uploadedFile ? uploadedFile.name : "";
});

dropZone.addEventListener("dragover", e => {
  e.preventDefault();
  dropZone.classList.add("drag-over");
});
["dragleave","dragend"].forEach(ev => dropZone.addEventListener(ev, () => dropZone.classList.remove("drag-over")));
dropZone.addEventListener("drop", e => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  uploadedFile = e.dataTransfer.files[0] || null;
  if (uploadedFile) fileName.textContent = uploadedFile.name;
});

/* ── Sample loader ─────────────────────────────────────────────────────────── */
const SAMPLE_META = {
  "sample_850.edi":       { desc: "Purchase Order (850)",   format: "X12"     },
  "sample_810.edi":       { desc: "Invoice (810)",          format: "X12"     },
  "sample_856.edi":       { desc: "Ship Notice (856)",      format: "X12"     },
  "sample_997.edi":       { desc: "Functional Ack (997)",   format: "X12"     },
  "sample_invoic.edi":    { desc: "INVOIC Message",         format: "EDIFACT" },
  "sample_orders.edi":    { desc: "ORDERS Message",         format: "EDIFACT" },
  "sample_desadv.edi":    { desc: "DESADV Message",         format: "EDIFACT" },
};

let samplesLoaded = false;

async function loadSamples() {
  if (samplesLoaded) return;
  try {
    const res = await fetch("/samples");
    const files = await res.json();
    const list = document.getElementById("sample-list");
    list.innerHTML = "";
    if (files.length === 0) { list.innerHTML = "<p class='loading-text'>No sample files found.</p>"; return; }
    files.forEach(f => {
      const meta = SAMPLE_META[f] || { desc: f, format: "EDI" };
      const fmtClass = meta.format === "EDIFACT" ? "badge-edifact" : "badge-x12";
      const card = document.createElement("div");
      card.className = "sample-card";
      card.innerHTML = `
        <div class="sample-card-info">
          <div class="sample-card-name">${f}</div>
          <div class="sample-card-desc">${meta.desc}</div>
        </div>
        <span class="sample-badge ${fmtClass}">${meta.format}</span>`;
      card.addEventListener("click", () => loadSampleFile(f));
      list.appendChild(card);
    });
    samplesLoaded = true;
  } catch { document.getElementById("sample-list").innerHTML = "<p class='loading-text'>Failed to load samples.</p>"; }
}

async function loadSampleFile(filename) {
  const res = await fetch(`/samples/${filename}`);
  const text = await res.text();
  document.getElementById("edi-input").value = text;
  // switch to paste tab and decode
  tabs.forEach(t => { t.classList.remove("active"); t.setAttribute("aria-selected","false"); });
  tabPanes.forEach(p => p.classList.remove("active"));
  document.querySelector('[data-tab="paste"]').classList.add("active");
  document.querySelector('[data-tab="paste"]').setAttribute("aria-selected","true");
  document.getElementById("tab-paste").classList.add("active");
  decode();
}

/* ── Decode ────────────────────────────────────────────────────────────────── */
document.getElementById("decode-btn").addEventListener("click", decode);
document.getElementById("clear-btn").addEventListener("click", () => {
  document.getElementById("edi-input").value = "";
  uploadedFile = null;
  fileName.textContent = "";
  showEmpty();
});

document.getElementById("edi-input").addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") decode();
});

async function decode() {
  const activeTab = document.querySelector(".tab.active")?.dataset.tab;
  let content = "";

  if (activeTab === "upload" && uploadedFile) {
    content = await uploadedFile.text();
  } else {
    content = document.getElementById("edi-input").value.trim();
  }

  if (!content) { showToast("No EDI content to decode"); return; }

  setLoading(true);
  try {
    const res = await fetch("/decode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content }),
    });
    const json = await res.json();
    if (!res.ok || !json.ok) throw new Error(json.error || "Decode failed");
    renderOutput(json.data);
  } catch (err) {
    renderError(err.message);
  } finally {
    setLoading(false);
  }
}

function setLoading(on) {
  const btn = document.getElementById("decode-btn");
  btn.disabled = on;
  btn.textContent = on ? "Decoding…" : "Decode";
}

/* ── Render output ─────────────────────────────────────────────────────────── */
let lastResult = null;

function renderOutput(data) {
  lastResult = data;
  const area  = document.getElementById("output-area");
  const acts  = document.getElementById("output-actions");
  acts.style.display = "flex";

  const fmt = data.format;
  const fmtClass = fmt === "EDIFACT" ? "format-edifact" : "format-x12";

  let html = `
    <div class="summary-card">
      <div class="summary-field">
        <label>Format</label>
        <value><span class="format-badge ${fmtClass}">${fmt}</span></value>
      </div>
      <div class="summary-field">
        <label>Sender</label>
        <value>${esc(data.sender || "—")}</value>
      </div>
      <div class="summary-field">
        <label>Receiver</label>
        <value>${esc(data.receiver || "—")}</value>
      </div>
      <div class="summary-field">
        <label>Date</label>
        <value>${esc(formatDate(data.date) || "—")}</value>
      </div>
      <div class="summary-field">
        <label>Control #</label>
        <value>${esc(data.control_number || "—")}</value>
      </div>
      <div class="summary-field">
        <label>Groups</label>
        <value>${data.groups.length}</value>
      </div>
      <div class="summary-field">
        <label>Segments</label>
        <value>${data.all_segments.length}</value>
      </div>
    </div>`;

  if (data.errors && data.errors.length) {
    data.errors.forEach(e => {
      html += `<div class="notice notice-warning">⚠ ${esc(e)}</div>`;
    });
  }

  data.groups.forEach((grp, gi) => {
    const txCount = grp.transactions.length;
    const grpLabel = grp.functional_id
      ? `Group ${gi + 1} — ${grp.functional_id}`
      : `Group ${gi + 1}`;

    html += `
      <div class="tree-node open" data-level="group">
        <div class="tree-header">
          <span class="tree-chevron">▶</span>
          <span class="tree-label">${esc(grpLabel)}</span>
          <span class="tree-sublabel">${esc(grp.sender)} → ${esc(grp.receiver)}</span>
          <span class="tree-count">${txCount} transaction${txCount !== 1 ? "s" : ""}</span>
        </div>
        <div class="tree-children">`;

    grp.transactions.forEach((tx, ti) => {
      const segCount = tx.segments.length;
      html += `
        <div class="tx-node open">
          <div class="tx-header">
            <span class="tree-chevron">▶</span>
            <span class="tx-id">${esc(tx.set_id)}</span>
            <span class="tx-name">${esc(tx.name)}</span>
            <span class="tx-ctrl"># ${esc(tx.control_number)}</span>
            <span class="tree-count">${segCount} seg${segCount !== 1 ? "s" : ""}</span>
          </div>
          <div class="tx-children">`;

      tx.segments.forEach(seg => { html += renderSegment(seg); });

      html += `</div></div>`;
    });

    html += `</div></div>`;
  });

  area.innerHTML = html;
  wireCollapsibles();
}

function renderSegment(seg) {
  const preview = seg.elements.map(e => e.value).filter(Boolean).join(" · ").slice(0, 60);
  let html = `
    <div class="seg-card">
      <div class="seg-header">
        <span class="seg-id">${esc(seg.id)}</span>
        <span class="seg-name">${esc(seg.name)}</span>
        <span class="seg-preview">${esc(preview)}</span>
        <span class="seg-chevron">▶</span>
      </div>
      <div class="seg-body">
        <div class="seg-raw">${esc(seg.raw)}</div>`;

  if (seg.elements && seg.elements.length) {
    html += `
        <table class="element-table">
          <thead><tr><th>#</th><th>Label</th><th>Value</th></tr></thead>
          <tbody>`;
    seg.elements.forEach(el => {
      html += `
            <tr>
              <td class="el-idx">${el.index}</td>
              <td class="el-label">${esc(el.label)}</td>
              <td class="el-value">${esc(el.value)}</td>
            </tr>`;
    });
    html += `</tbody></table>`;
  } else {
    html += `<p style="color:var(--text-muted);font-size:12px">No elements</p>`;
  }

  html += `</div></div>`;
  return html;
}

function renderError(msg) {
  document.getElementById("output-area").innerHTML =
    `<div class="notice notice-error">✕ ${esc(msg)}</div>`;
  document.getElementById("output-actions").style.display = "none";
}

function showEmpty() {
  document.getElementById("output-area").innerHTML = `
    <div class="empty-state">
      <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
        <rect x="8" y="6" width="32" height="36" rx="4" stroke="#cbd5e1" stroke-width="2"/>
        <path d="M16 16h16M16 22h12M16 28h8" stroke="#cbd5e1" stroke-width="2" stroke-linecap="round"/>
      </svg>
      <p>Decoded EDI will appear here</p>
    </div>`;
  document.getElementById("output-actions").style.display = "none";
  lastResult = null;
}

/* ── Collapsible wiring ─────────────────────────────────────────────────────── */
function wireCollapsibles() {
  document.querySelectorAll(".tree-header").forEach(h => {
    h.addEventListener("click", () => h.closest(".tree-node").classList.toggle("open"));
  });
  document.querySelectorAll(".tx-header").forEach(h => {
    h.addEventListener("click", () => h.closest(".tx-node").classList.toggle("open"));
  });
  document.querySelectorAll(".seg-header").forEach(h => {
    h.addEventListener("click", () => h.closest(".seg-card").classList.toggle("open"));
  });
}

document.getElementById("expand-all-btn").addEventListener("click", () => {
  document.querySelectorAll(".tree-node,.tx-node,.seg-card").forEach(n => n.classList.add("open"));
});
document.getElementById("collapse-all-btn").addEventListener("click", () => {
  document.querySelectorAll(".tree-node,.tx-node,.seg-card").forEach(n => n.classList.remove("open"));
});

/* ── Copy JSON ──────────────────────────────────────────────────────────────── */
document.getElementById("copy-json-btn").addEventListener("click", () => {
  if (!lastResult) return;
  navigator.clipboard.writeText(JSON.stringify(lastResult, null, 2))
    .then(() => showToast("JSON copied to clipboard"))
    .catch(() => showToast("Failed to copy"));
});

/* ── Toast ──────────────────────────────────────────────────────────────────── */
let toastTimer;
function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 2500);
}

/* ── Helpers ────────────────────────────────────────────────────────────────── */
function esc(s) {
  if (s == null) return "";
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatDate(d) {
  if (!d) return d;
  if (d.length === 8) return `${d.slice(0,4)}-${d.slice(4,6)}-${d.slice(6,8)}`;
  if (d.length === 6) return `20${d.slice(0,2)}-${d.slice(2,4)}-${d.slice(4,6)}`;
  return d;
}
