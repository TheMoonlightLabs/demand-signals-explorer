(() => {
  const grid = document.getElementById("signals-grid");
  const statsBar = document.getElementById("stats-bar");
  const metaPill = document.getElementById("meta-pill");
  const searchEl = document.getElementById("search-input");
  const sevEl = document.getElementById("severity-filter");
  const statusEl = document.getElementById("status-filter");

  let allSignals = [];

  async function init() {
    try {
      const res = await fetch("./data/signals.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      allSignals = data.signals || [];
      metaPill.textContent = `SCHEMA v${data.schema_version || "1.0"} // ${allSignals.length} SIGNALS`;
      render();
    } catch (err) {
      grid.innerHTML = `<div class="card">Failed to load data/signals.json: ${escapeHtml(err.message)}</div>`;
    }
  }

  [searchEl, sevEl, statusEl].forEach((el) => el.addEventListener("input", render));

  function render() {
    const q = searchEl.value.trim().toLowerCase();
    const sev = sevEl.value;
    const st = statusEl.value;

    const filtered = allSignals.filter((s) => {
      if (sev !== "all" && s.severity !== sev) return false;
      if (st !== "all" && s.gap_status !== st) return false;
      if (q) {
        const hay = `${s.title} ${s.cluster} ${s.summary} ${s.recommended_solution}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const totalEngagement = filtered.reduce((acc, s) => {
      return acc + (s.evidence || []).reduce((eAcc, ev) => eAcc + (ev.likes || 0) + (ev.comments || 0), 0);
    }, 0);
    const openCount = filtered.filter((s) => s.gap_status === "open").length;

    statsBar.innerHTML = `
      <div class="stat-card"><span class="val">${filtered.length}</span><span class="lbl">Matching Signals</span></div>
      <div class="stat-card"><span class="val">${openCount}</span><span class="lbl">Open Gaps</span></div>
      <div class="stat-card"><span class="val">${totalEngagement.toLocaleString()}</span><span class="lbl">Total Engagement</span></div>
    `;

    grid.innerHTML = "";
    filtered.forEach((s) => grid.appendChild(renderCard(s)));
  }

  function renderCard(s) {
    const card = document.createElement("article");
    card.className = "card";
    const evHtml = (s.evidence || []).map((ev) => `
      <a class="ev-item" href="${escapeHtml(ev.url)}" target="_blank" rel="noopener">
        <span><span class="ev-plat">${escapeHtml(ev.platform)}</span>${escapeHtml(ev.title)}</span>
        <span class="ev-stats">${ev.likes || 0}▲ &middot; ${ev.comments || 0}💬</span>
      </a>
    `).join("");

    const claimed = (s.claimed_by || []).length ? s.claimed_by.join(", ") : "Unclaimed";

    card.innerHTML = `
      <div class="card-hdr">
        <div class="card-title">${escapeHtml(s.title)}</div>
        <div class="badges">
          <span class="badge sev-${escapeHtml(s.severity)}">${escapeHtml(s.severity)}</span>
          <span class="badge gap-${escapeHtml(s.gap_status)}">${escapeHtml(s.gap_status.replace("_", " "))}</span>
        </div>
      </div>
      <p class="summary">${escapeHtml(s.summary)}</p>
      <p class="wtp"><strong>Willingness to Pay:</strong> ${escapeHtml(s.willingness_to_pay || "N/A")}</p>
      <p class="wtp"><strong>Recommended Build:</strong> ${escapeHtml(s.recommended_solution || "N/A")}</p>
      <div class="evidence-list">${evHtml}</div>
      <div class="card-foot">
        <span class="claimed">Cluster: ${escapeHtml(s.cluster)} &middot; Claimed: ${escapeHtml(claimed)}</span>
        <button class="btn-copy">Copy Brief (MD)</button>
      </div>
    `;

    card.querySelector(".btn-copy").addEventListener("click", (e) => {
      const md = `## ${s.title}\n- **Severity:** ${s.severity} | **Status:** ${s.gap_status}\n- **Summary:** ${s.summary}\n- **Recommended:** ${s.recommended_solution}\n`;
      navigator.clipboard?.writeText(md);
      e.target.textContent = "Copied!";
      setTimeout(() => (e.target.textContent = "Copy Brief (MD)"), 1500);
    });

    return card;
  }

  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[c]));
  }

  init();
})();
