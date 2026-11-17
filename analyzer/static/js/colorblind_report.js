
const MANIFEST_PATH = "colorblind-checker/manifest.json";
let manifest = [];

async function fetchWithRetry(url, options = {}, retries = 3) {
    for (let i = 0; i < retries; i++) {
        try {
            const res = await fetch(url, options);
            if (res.ok) return res;
            if (res.status === 404 || res.status === 401 || res.status === 429) {
                console.warn(`[Retry ${i + 1}/${retries}] Supabase dropped ${url}, retrying...`);
                await new Promise(r => setTimeout(r, 400 * (i + 1)));
                continue;
            }
            return res;
        } catch (err) {
            if (i === retries - 1) throw err;
            await new Promise(r => setTimeout(r, 400 * (i + 1)));
        }
    }
    throw new Error(`Failed to fetch ${url} after ${retries} attempts`);
}

function renderPageList() {
    const pageList = document.getElementById("pageList");
    pageList.innerHTML = '';

    manifest.forEach((item, index) => {
        const el = document.createElement('div');
        el.className = 'page-item';
        el.innerHTML = `
          <div class="page-item-title">${item.title || item.page}</div>
          <div class="page-item-meta">${item.url}</div>
        `;

        el.addEventListener('click', () => {
            document.querySelectorAll('.page-item').forEach(x => x.classList.remove('active'));
            el.classList.add('active');
            renderResults(item);
        });

        pageList.appendChild(el);
        if (index === 0) el.click(); // Auto-select first item
    });
}

function renderResults(item) {
    document.getElementById("detailTitle").textContent = item.title;
    document.getElementById("pageTitle").textContent = item.title;
    document.getElementById("pageUrl").textContent = item.url;

    const container = document.getElementById("results");

    if (!item.ok) {
        container.innerHTML = `<div class="empty-state" style="grid-column: span 2;">Error generating screenshots: ${item.error}</div>`;
        return;
    }

    container.innerHTML = `
        <div class="image-card">
          <div class="image-header">Protanopia (Red-Blind)</div>
          <div class="image-wrapper">
            <img src="colorblind-checker/${item.protanopia}" alt="Protanopia simulation for ${item.title}">
          </div>
        </div>
        <div class="image-card">
          <div class="image-header">Deuteranopia (Green-Blind)</div>
          <div class="image-wrapper">
            <img src="colorblind-checker/${item.deuteranopia}" alt="Deuteranopia simulation for ${item.title}">
          </div>
        </div>
        <div class="image-card">
          <div class="image-header">Tritanopia (Blue-Blind)</div>
          <div class="image-wrapper">
            <img src="colorblind-checker/${item.tritanopia}" alt="Tritanopia simulation for ${item.title}">
          </div>
        </div>
        <div class="image-card">
          <div class="image-header">Achromatopsia (Grayscale)</div>
          <div class="image-wrapper">
            <img src="colorblind-checker/${item.achromatopsia}" alt="Achromatopsia simulation for ${item.title}">
          </div>
        </div>
      `;
}

async function init() {
    try {
        const res = await fetchWithRetry(MANIFEST_PATH, { cache: "no-store" });
        if (!res.ok) throw new Error(`Status ${res.status}`);
        manifest = await res.json();
        renderPageList();
    } catch (err) {
        document.getElementById("results").innerHTML =
            `<div class="empty-state" style="grid-column: span 2;">Failed to load manifest: ${err.message}</div>`;
    }
}

init();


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
