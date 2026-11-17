
const MANIFEST_PATH = "contrast-checker/manifest.json";

let manifest = [];
let filteredManifest = [];
let currentPageData = null;

const pageList = document.getElementById("pageList");
const pageSearchInput = document.getElementById("pageSearchInput");

const searchInput = document.getElementById("searchInput");
const sortSelect = document.getElementById("sortSelect");
const issueTypeSelect = document.getElementById("issueTypeSelect");
const failedOnly = document.getElementById("failedOnly");
const visibleOnly = document.getElementById("visibleOnly");
const showHidden = document.getElementById("showHidden");


async function fetchWithRetry(url, options = {}, retries = 3) {
    for (let i = 0; i < retries; i++) {
        try {
            const res = await fetch(url, options);
            if (res.ok) return res;
            
            // If we get a 404 or 401 from a rate limit / dropped connection, wait and try again
            if (res.status === 404 || res.status === 401 || res.status === 429) {
                console.warn(`[Retry ${i + 1}/${retries}] Supabase dropped ${url}, retrying...`);
                await new Promise(r => setTimeout(r, 400 * (i + 1))); // Exponential backoff
                continue;
            }
            return res; // If it's a hard error like 500, just return it
        } catch (err) {
            if (i === retries - 1) throw err;
            await new Promise(r => setTimeout(r, 400 * (i + 1)));
        }
    }
    throw new Error(`Failed to fetch ${url} after ${retries} attempts`);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function severityClass(severity) {
  const s = String(severity || "").toLowerCase();
  if (s === "critical" || s === "serious") return "badge-critical";
  if (s === "moderate" || s === "warning") return "badge-warning";
  if (s === "pass" || s === "ok") return "badge-ok";
  return "badge-muted";
}

function boolBadge(label, ok) {
  return `<span class="badge ${ok ? "badge-ok" : "badge-muted"}">${escapeHtml(label)}</span>`;
}

function getPairs(raw) {
  if (Array.isArray(raw?.pairs)) return raw.pairs;
  if (Array.isArray(raw)) {
    const first = raw[0];
    if (first && Array.isArray(first.pairs)) return first.pairs;
  }
  return [];
}

function getPageMeta(raw) {
  if (Array.isArray(raw) && raw[0]) {
    return { url: raw[0].url || "", title: raw[0].title || "" };
  }
  return { url: raw?.url || "", title: raw?.title || "" };
}

function updateSummary(pairs) {
  const total = pairs.length;
  const visibleFails = pairs.filter(p => p.isVisible && (!p.aa || !p.aaa)).length;
  const hiddenFails = pairs.filter(p => !p.isVisible && (!p.aa || !p.aaa)).length;
  const worst = pairs.length ? Math.min(...pairs.map(p => Number(p.contrastRatio || 999))) : null;

  document.getElementById("totalPairs").textContent = total;
  document.getElementById("visibleFailures").textContent = visibleFails;
  document.getElementById("hiddenFailures").textContent = hiddenFails;
  document.getElementById("worstRatio").textContent = worst !== null ? worst.toFixed(2) : "-";
}

function filterPairs(pairs) {
  const q = searchInput.value.trim().toLowerCase();
  const failed = failedOnly.checked;
  const visible = visibleOnly.checked;
  const includeHidden = showHidden.checked;
  const issueType = issueTypeSelect.value;

  return pairs.filter(p => {
    if (failed && p.aa && (p.isLargeText ? p.aaLarge : true)) return false;
    if (visible && !p.isVisible) return false;
    if (!includeHidden && !visible && !p.isVisible) return false;
    if (issueType !== "all" && String(p.issueType || "") !== issueType) return false;

    if (!q) return true;

    const haystack = [
      p.text, p.selector, p.xpath, p.tag, p.color, p.background, p.suggestedFix?.hex
    ].filter(Boolean).join(" ").toLowerCase();

    return haystack.includes(q);
  });
}

function sortPairs(pairs) {
  const mode = sortSelect.value;
  return [...pairs].sort((a, b) => {
    if (mode === "severity") {
      const order = { critical: 1, serious: 2, moderate: 3, warning: 4, minor: 5 };
      return (order[a.severity] || 99) - (order[b.severity] || 99);
    }
    if (mode === "text") {
      return String(a.text || "").localeCompare(String(b.text || ""));
    }
    return Number(a.contrastRatio || 999) - Number(b.contrastRatio || 999);
  });
}

function renderResults(raw) {
  const pairs = getPairs(raw);
  const meta = getPageMeta(raw);

  document.getElementById("detailTitle").textContent = meta.title || "Report Details";
  document.getElementById("pageTitle").textContent = meta.title || "-";
  document.getElementById("pageUrl").textContent = meta.url || "-";

  updateSummary(pairs);

  const filtered = sortPairs(filterPairs(pairs));
  const container = document.getElementById("results");

  if (!filtered.length) {
    container.innerHTML = `<div class="empty-state">No results match the current filters.</div>`;
    return;
  }

  container.innerHTML = filtered.map(pair => {
    const ratio = Number(pair.contrastRatio || 0).toFixed(2);
    const aaPass = !!pair.aa;
    const aaaPass = !!pair.aaa;
    const aaLargePass = !!pair.aaLarge;
    const visible = !!pair.isVisible;
    const fixHex = pair.suggestedFix?.hex || "-";
    const fixRatio = pair.suggestedFix?.ratio != null ? Number(pair.suggestedFix.ratio).toFixed(2) : "-";
    const screenshot = pair.screenshot || "";
    const fg = pair.color || "";
    const bg = pair.background || "";

    return `
          <div class="result-card">
            <div class="thumb">
              ${screenshot ? `<img src="${screenshot}" alt="Contrast sample">` : `<span style="color:var(--muted);font-size:0.85rem;">No preview</span>`}
            </div>
            <div class="result-main">
              <div class="result-text">${escapeHtml(pair.text || "(No text)")}</div>

              <div class="badge-row">
                <span class="badge ${severityClass(pair.severity)}">${escapeHtml(pair.severity || "unknown")}</span>
                ${boolBadge("Visible", visible)}
                ${boolBadge("AA", aaPass)}
                ${boolBadge("AAA", aaaPass)}
                ${boolBadge("AA Large", aaLargePass)}
                <span class="badge badge-muted">${escapeHtml(pair.issueType || "unknown")}</span>
              </div>

              <div class="detail-grid">
                <div class="detail-item"><strong>Contrast:</strong> ${ratio}</div>
                <div class="detail-item"><strong>Tag:</strong> ${escapeHtml(pair.tag || "-")}</div>
                <div class="detail-item"><strong>Font size:</strong> ${escapeHtml(pair.fontSize || "-")}</div>
                <div class="detail-item"><strong>Font weight:</strong> ${escapeHtml(pair.fontWeight || "-")}</div>
                <div class="detail-item"><strong>Large text:</strong> ${pair.isLargeText ? "Yes" : "No"}</div>
                <div class="detail-item"><strong>Suggested fix:</strong> ${escapeHtml(fixHex)} (${fixRatio})</div>
              </div>

              <div class="swatches">
                <div class="swatch">
                  <span class="chip" style="background:${escapeHtml(fg)}"></span>
                  <span>FG: ${escapeHtml(fg || "-")}</span>
                </div>
                <div class="swatch">
                  <span class="chip" style="background:${escapeHtml(bg)}"></span>
                  <span>BG: ${escapeHtml(bg || "-")}</span>
                </div>
              </div>

              <div class="code-block"><strong>Selector:</strong> ${escapeHtml(pair.selector || "-")}</div>
              ${pair.xpath ? `<div class="code-block"><strong>XPath:</strong> ${escapeHtml(pair.xpath)}</div>` : ''}
            </div>
          </div>
        `;
  }).join("");
}

async function loadPageJson(file) {
  const res = await fetchWithRetry(`contrast-checker/${file}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Could not load page data: ${res.status}`);
  return await res.json();
}

function renderPageList() {
  pageList.innerHTML = '';
  if (!filteredManifest.length) {
    pageList.innerHTML = '<div class="empty-state" style="padding: 20px;">No matching pages</div>';
    return;
  }

  filteredManifest.forEach((item, index) => {
    const el = document.createElement('div');
    el.className = 'page-item';
    el.innerHTML = `
          <div class="page-item-title">${escapeHtml(item.title || item.page || 'Untitled')}</div>
          <div class="page-item-meta">${escapeHtml(item.url || '')}</div>
        `;

    el.addEventListener('click', async () => {
      document.querySelectorAll('.page-item').forEach(x => x.classList.remove('active'));
      el.classList.add('active');

      const file = item.file || item.json || item.filename;
      try {
        currentPageData = await loadPageJson(file);
        renderResults(currentPageData);
      } catch (err) {
        document.getElementById("results").innerHTML = `<div class="empty-state">Failed to load data: ${escapeHtml(err.message)}</div>`;
      }
    });

    pageList.appendChild(el);

    // Auto-select the first item on initial load
    if (index === 0 && !currentPageData) {
      setTimeout(() => el.click(), 0);
    }
  });
}

pageSearchInput.addEventListener('input', () => {
  const term = pageSearchInput.value.trim().toLowerCase();
  filteredManifest = manifest.filter(item => {
    const haystack = `${item.title || ''} ${item.url || ''}`.toLowerCase();
    return haystack.includes(term);
  });
  renderPageList();
});

async function loadManifest() {
  const res = await fetchWithRetry(MANIFEST_PATH, { cache: "no-store" });
  if (!res.ok) throw new Error(`Could not load manifest: ${res.status}`);
  manifest = await res.json();
  filteredManifest = [...manifest];
  renderPageList();
}
async function init() {
  try {
    await loadManifest();
  } catch (err) {
    console.warn("Initial contrast manifest load failed, attempting one final retry...");
    await new Promise(r => setTimeout(r, 1000));
    try {
      await loadManifest();
    } catch (finalErr) {
      const resultsContainer = document.getElementById("results");
      if (resultsContainer) {
          resultsContainer.innerHTML = `<div class="empty-state">Failed to load contrast report: ${escapeHtml(finalErr.message)}</div>`;
      }
    }
  }
}

// Attach filters for the main content area
searchInput.addEventListener("input", () => currentPageData && renderResults(currentPageData));
sortSelect.addEventListener("change", () => currentPageData && renderResults(currentPageData));
failedOnly.addEventListener("change", () => currentPageData && renderResults(currentPageData));
visibleOnly.addEventListener("change", () => currentPageData && renderResults(currentPageData));
showHidden.addEventListener("change", () => currentPageData && renderResults(currentPageData));
issueTypeSelect.addEventListener("change", () => currentPageData && renderResults(currentPageData));

init();

// Navigation logic matching other tools
function getCurrentJobIdForNav() {
  const params = new URLSearchParams(window.location.search);
  const queryJobId = params.get('job_id');
  if (queryJobId) return queryJobId;
  const jobMatch = window.location.pathname.match(/\/jobs\/([^/]+)\//);
  return jobMatch ? decodeURIComponent(jobMatch[1]) : null;
}

function buildTopNav() {
  // Safely grab the Job ID specifically for the navigation
  function getNavJobId() {
    const params = new URLSearchParams(window.location.search);
    const queryJobId = params.get('job_id');
    if (queryJobId) return queryJobId;
    const jobMatch = window.location.pathname.match(/\/jobs\/([^/]+)\//);
    return jobMatch ? decodeURIComponent(jobMatch[1]) : null;
  }

  const jobId = getNavJobId();
  const path = window.location.pathname;
  const baseJobPath = jobId ? `/jobs/${jobId}` : null;

  const links = {
    dashboardLink: '/hub',
    virtualScreenreaderLink: baseJobPath ? `${baseJobPath}/virtual_screenreader.html` : '#',
    domTreeLink: baseJobPath ? `${baseJobPath}/dom_tree.html` : '#',
    tabMapLink: baseJobPath ? `${baseJobPath}/tab_map.html` : '#',
    contrastReportLink: baseJobPath ? `${baseJobPath}/contrast_report.html` : '#',
    colorblindReportLink: baseJobPath ? `${baseJobPath}/colorblind_report.html` : '#',
  };

  Object.entries(links).forEach(([id, href]) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.href = href;
    if (href === '#') {
      el.classList.add('is-disabled');
      el.setAttribute('aria-disabled', 'true');
    }
  });

  const currentMap = [
    ['dashboardLink', /\/hub\/?$/],
    ['virtualScreenreaderLink', /\/jobs\/[^/]+\/virtual_screenreader\.html$/],
    ['domTreeLink', /\/jobs\/[^/]+\/dom_tree\.html$/],
    ['tabMapLink', /\/jobs\/[^/]+\/tab_map\.html$/],
    ['contrastReportLink', /\/jobs\/[^/]+\/contrast_report\.html$/],
    ['colorblindReportLink', /\/jobs\/[^/]+\/colorblind_report\.html$/],
  ];

  currentMap.forEach(([id, regex]) => {
    const el = document.getElementById(id);
    if (el && regex.test(path)) {
      el.classList.add('is-current');
      el.setAttribute('aria-current', 'page');
    }
  });
}

// Initialize the navigation
buildTopNav();
