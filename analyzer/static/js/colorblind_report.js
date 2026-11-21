const MANIFEST_PATH = "colorblind-checker/manifest.json";
let manifest = [];

function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function encodePath(path) {
    return String(path ?? "")
        .split("/")
        .map(segment => encodeURIComponent(segment))
        .join("/");
}

async function fetchWithRetry(url, options = {}, retries = 3) {
    let lastStatus = null;
    for (let i = 0; i < retries; i++) {
        try {
            const res = await fetch(url, options);
            if (res.ok) return res;
            lastStatus = res.status;
            if (res.status === 404 || res.status === 401 || res.status === 429) {
                console.warn(`[Retry ${i + 1}/${retries}] Supabase dropped ${url} (${res.status}), retrying...`);
                await new Promise(r => setTimeout(r, 400 * (i + 1)));
                continue;
            }
            return res;
        } catch (err) {
            if (i === retries - 1) throw err;
            await new Promise(r => setTimeout(r, 400 * (i + 1)));
        }
    }
    throw new Error(`Failed to fetch ${url} after ${retries} attempts (HTTP ${lastStatus || "unknown"})`);
}

function attachImgRetry(img, baseSrc, maxRetries = 3) {
    let retries = 0;
    img.onerror = () => {
        if (retries < maxRetries) {
            retries++;
            console.warn(`[Retry ${retries}/${maxRetries}] Colorblind image dropped (${baseSrc}), retrying...`);
            setTimeout(() => {
                img.src = `${baseSrc}?retry=${Date.now()}`;
            }, 500 * retries);
        } else {
            img.onerror = null;
            const wrapper = img.parentElement;
            if (wrapper) {
                wrapper.innerHTML = `<div class="empty-state">Image could not be loaded.</div>`;
            }
        }
    };
}

function renderPageList() {
    const pageList = document.getElementById("pageList");
    pageList.innerHTML = "";

    if (!manifest.length) {
        pageList.innerHTML = `<div class="empty-state" style="padding: 20px;">No pages found</div>`;
        return;
    }

    manifest.forEach((item, index) => {
        const el = document.createElement("div");
        el.className = "page-item";
        el.innerHTML = `
          <div class="page-item-title">${escapeHtml(item.title || item.page || "Untitled")}</div>
          <div class="page-item-meta">${escapeHtml(item.url || "")}</div>
        `;

        el.addEventListener("click", () => {
            document.querySelectorAll(".page-item").forEach(x => x.classList.remove("active"));
            el.classList.add("active");
            renderResults(item);
        });

        pageList.appendChild(el);
        if (index === 0) el.click(); // Auto-select first item
    });
}

function renderResults(item) {
    const title = item.title || item.page || "Untitled";
    document.getElementById("detailTitle").textContent = title;
    document.getElementById("pageTitle").textContent = title;
    document.getElementById("pageUrl").textContent = item.url || "";

    const container = document.getElementById("results");

    if (!item.ok) {
        container.innerHTML = `<div class="empty-state" style="grid-column: span 2;">Error generating screenshots: ${escapeHtml(item.error || "Unknown error")}</div>`;
        return;
    }

    const simulations = [
        { label: "Protanopia (Red-Blind)", altPrefix: "Protanopia simulation", file: item.protanopia },
        { label: "Deuteranopia (Green-Blind)", altPrefix: "Deuteranopia simulation", file: item.deuteranopia },
        { label: "Tritanopia (Blue-Blind)", altPrefix: "Tritanopia simulation", file: item.tritanopia },
        { label: "Achromatopsia (Grayscale)", altPrefix: "Achromatopsia simulation", file: item.achromatopsia },
    ];

    container.innerHTML = simulations.map(sim => {
        const src = sim.file ? `colorblind-checker/${encodePath(sim.file)}` : "";
        return `
        <div class="image-card">
          <div class="image-header">${escapeHtml(sim.label)}</div>
          <div class="image-wrapper">
            ${src
                ? `<img src="${escapeHtml(src)}" data-base-src="${escapeHtml(src)}" alt="${escapeHtml(`${sim.altPrefix} for ${title}`)}">`
                : `<div class="empty-state">No image available.</div>`
            }
          </div>
        </div>
      `;
    }).join("");

    container.querySelectorAll("img[data-base-src]").forEach(img => {
        attachImgRetry(img, img.getAttribute("data-base-src"));
    });
}

async function loadManifest() {
    const res = await fetchWithRetry(MANIFEST_PATH, { cache: "no-store" });
    if (!res.ok) throw new Error(`Status ${res.status}`);
    manifest = await res.json();
    renderPageList();
}

async function init() {
    try {
        await loadManifest();
    } catch (err) {
        console.warn("Initial colorblind manifest load failed, attempting one final retry...", err);
        await new Promise(r => setTimeout(r, 1000));
        try {
            await loadManifest();
        } catch (finalErr) {
            const results = document.getElementById("results");
            if (results) {
                results.innerHTML =
                    `<div class="empty-state" style="grid-column: span 2;">Failed to load manifest: ${escapeHtml(finalErr.message)}</div>`;
            }
        }
    }
}

init();

function buildTopNav() {
    function getNavJobId() {
        const params = new URLSearchParams(window.location.search);
        const queryJobId = params.get("job_id");
        if (queryJobId) return queryJobId;
        const jobMatch = window.location.pathname.match(/\/jobs\/([^/]+)\//);
        return jobMatch ? decodeURIComponent(jobMatch[1]) : null;
    }

    const jobId = getNavJobId();
    const path = window.location.pathname;
    const baseJobPath = jobId ? `/jobs/${encodeURIComponent(jobId)}` : null;

    const links = {
        dashboardLink: "/hub",
        virtualScreenreaderLink: baseJobPath ? `${baseJobPath}/virtual_screenreader.html` : "#",
        domTreeLink: baseJobPath ? `${baseJobPath}/dom_tree.html` : "#",
        tabMapLink: baseJobPath ? `${baseJobPath}/tab_map.html` : "#",
        contrastReportLink: baseJobPath ? `${baseJobPath}/contrast_report.html` : "#",
        colorblindReportLink: baseJobPath ? `${baseJobPath}/colorblind_report.html` : "#",
    };

    Object.entries(links).forEach(([id, href]) => {
        const el = document.getElementById(id);
        if (!el) return;
        el.href = href;
        if (href === "#") {
            el.classList.add("is-disabled");
            el.setAttribute("aria-disabled", "true");
        }
    });

    const currentMap = [
        ["dashboardLink", /\/hub\/?$/],
        ["virtualScreenreaderLink", /\/jobs\/[^/]+\/virtual_screenreader\.html$/],
        ["domTreeLink", /\/jobs\/[^/]+\/dom_tree\.html$/],
        ["tabMapLink", /\/jobs\/[^/]+\/tab_map\.html$/],
        ["contrastReportLink", /\/jobs\/[^/]+\/contrast_report\.html$/],
        ["colorblindReportLink", /\/jobs\/[^/]+\/colorblind_report\.html$/],
    ];

    currentMap.forEach(([id, regex]) => {
        const el = document.getElementById(id);
        if (el && regex.test(path)) {
            el.classList.add("is-current");
            el.setAttribute("aria-current", "page");
        }
    });
}

buildTopNav();