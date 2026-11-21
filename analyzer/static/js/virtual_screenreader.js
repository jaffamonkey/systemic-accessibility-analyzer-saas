
function getJobId() {
  const match = window.location.pathname.match(/\/jobs\/([^/]+)\/virtual_screenreader\.html$/);
  return match ? decodeURIComponent(match[1]) : null;
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

async function loadJson(url) {
  let lastStatus = null;
  for (let i = 0; i < 3; i++) {
    try {
      const res = await fetch(url, { cache: 'no-store' });
      if (res.ok) return await res.json();
      lastStatus = res.status;
      if (res.status === 404 || res.status === 401 || res.status === 429) {
        console.warn(`[Retry ${i + 1}/3] Supabase dropped ${url} (${res.status}), retrying...`);
        await new Promise(r => setTimeout(r, 400 * (i + 1)));
        continue;
      }
      throw new Error(`HTTP ${res.status}`);
    } catch (err) {
      if (i === 2) throw err;
      await new Promise(r => setTimeout(r, 400 * (i + 1)));
    }
  }
  throw new Error(`HTTP ${lastStatus || 'unknown'} after 3 retries`);
}

async function init() {
  const pageList = document.getElementById('pageList');
  const transcript = document.getElementById('transcript');
  const detailTitle = document.getElementById('detailTitle');
  const detailMeta = document.getElementById('detailMeta');
  const searchInput = document.getElementById('searchInput');
  const copyBtn = document.getElementById('copyBtn');

  const jobId = getJobId();
  if (!jobId) {
    transcript.textContent = 'Could not determine job ID from URL.';
    return;
  }

  const manifestUrl = `/jobs/${jobId}/virtual-screenreader/manifest.json`;
  let manifest = [];
  try {
      manifest = await loadJson(manifestUrl);
  } catch (error) {
      console.warn("Failed to load initial manifest, retrying once more...", error);
      await new Promise(r => setTimeout(r, 1000));
      manifest = await loadJson(manifestUrl); // Final fallback attempt
  }
  let filtered = [...manifest];
  let currentLines = [];

  function renderList() {
    pageList.innerHTML = '';
    if (!filtered.length) {
      pageList.innerHTML = '<div class="empty">No matching pages</div>';
      return;
    }

    filtered.forEach((item, index) => {
      const el = document.createElement('div');
      el.className = 'page-item';
      el.innerHTML = `
            <div class="page-item-title">${escapeHtml(item.title || item.page || 'Untitled')}</div>
            <div class="page-item-meta">${escapeHtml(item.url || '')}</div>
            <div class="page-item-meta">${item.line_count || 0} lines</div>
          `;
      el.addEventListener('click', async () => {
        document.querySelectorAll('.page-item').forEach(x => x.classList.remove('active'));
        el.classList.add('active');

        const reportUrl = `/jobs/${jobId}/virtual-screenreader/${encodeURIComponent(item.report)}`;
        const report = await loadJson(reportUrl);

        currentLines = Array.isArray(report.lines) ? report.lines : [];
        detailTitle.textContent = report.title || report.page || 'Output';
        detailMeta.textContent = report.url || '';
        transcript.textContent = currentLines.join('\n');
      });

      pageList.appendChild(el);

      if (index === 0) {
        setTimeout(() => el.click(), 0);
      }
    });
  }

  searchInput.addEventListener('input', () => {
    const term = searchInput.value.trim().toLowerCase();
    filtered = manifest.filter(item => {
      const haystack = `${item.title || ''} ${item.url || ''}`.toLowerCase();
      return haystack.includes(term);
    });
    renderList();
  });

  copyBtn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(currentLines.join('\n'));
      copyBtn.textContent = 'Copied';
      setTimeout(() => { copyBtn.textContent = 'Copy transcript'; }, 1200);
    } catch {
      copyBtn.textContent = 'Copy failed';
      setTimeout(() => { copyBtn.textContent = 'Copy transcript'; }, 1200);
    }
  });

  renderList();
}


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


init().catch((err) => {
  const transcript = document.getElementById('transcript');
  if (transcript) {
    transcript.textContent = `Could not load virtual screenreader output: ${err.message}`;
  }
});
