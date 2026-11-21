
function getJobId() {
  const match = window.location.pathname.match(/\/jobs\/([^/]+)\/dom_tree\.html$/);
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

function createTreeNodeElement(node, isRoot = false) {
  const wrapper = document.createElement('div');
  wrapper.className = isRoot ? 'tree-node tree-root' : 'tree-node';

  const header = document.createElement('div');
  header.className = 'tree-header';

  const hasChildren = Array.isArray(node.children) && node.children.length > 0;

  const toggle = document.createElement('span');
  toggle.className = 'tree-toggle';
  toggle.textContent = hasChildren ? '▼' : '•';
  header.appendChild(toggle);

  const tagSpan = document.createElement('span');
  tagSpan.className = 'token-tag';
  tagSpan.textContent = `<${node.tag || 'node'}>`;
  header.appendChild(tagSpan);

  if (node.role && node.role !== node.tag) {
    const roleSpan = document.createElement('span');
    roleSpan.className = 'token-role';
    roleSpan.textContent = `role: ${node.role}`;
    header.appendChild(roleSpan);
  }

  if (node.name && node.name.trim() !== '') {
    const nameSpan = document.createElement('span');
    nameSpan.className = 'token-name';
    const cleanName = node.name.replace(/\n/g, '\\n');
    nameSpan.textContent = `"${cleanName.length > 40 ? cleanName.substring(0, 40) + '...' : cleanName}"`;
    header.appendChild(nameSpan);
  }

  wrapper.appendChild(header);

  if (hasChildren) {
    const childrenContainer = document.createElement('div');
    childrenContainer.className = 'tree-children';

    node.children.forEach(child => {
      childrenContainer.appendChild(createTreeNodeElement(child, false));
    });
    wrapper.appendChild(childrenContainer);

    header.addEventListener('click', (e) => {
      e.stopPropagation();
      wrapper.classList.toggle('collapsed');
      toggle.textContent = wrapper.classList.contains('collapsed') ? '▶' : '▼';
    });
  } else {
    toggle.style.visibility = 'hidden';
  }

  return wrapper;
}

async function init() {
  const pageList = document.getElementById('pageList');
  const treeViewer = document.getElementById('treeViewer');
  const detailTitle = document.getElementById('detailTitle');
  const detailMeta = document.getElementById('detailMeta');
  const nodeCountBadge = document.getElementById('nodeCountBadge');
  const searchInput = document.getElementById('searchInput');
  const expandAllBtn = document.getElementById('expandAllBtn');
  const collapseAllBtn = document.getElementById('collapseAllBtn');
  const copyJsonBtn = document.getElementById('copyJsonBtn');

  const jobId = getJobId();
  if (!jobId) {
    treeViewer.textContent = 'Could not determine job ID from URL.';
    return;
  }

  const manifestUrl = `/jobs/${jobId}/dom-tree/manifest.json`;
  let manifest = [];
  try {
      manifest = await loadJson(manifestUrl);
  } catch (error) {
      console.warn("Failed to load initial manifest, retrying once more...", error);
      await new Promise(r => setTimeout(r, 1000));
      manifest = await loadJson(manifestUrl); // One final hail-mary attempt
  }
  let filtered = [...manifest];
  let currentRawJson = '';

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
          `;
      el.addEventListener('click', async () => {
        document.querySelectorAll('.page-item').forEach(x => x.classList.remove('active'));
        el.classList.add('active');

        const reportUrl = `/jobs/${jobId}/dom-tree/${encodeURIComponent(item.report)}`;
        try {
          const treeData = await loadJson(reportUrl);
          currentRawJson = JSON.stringify(treeData, null, 2);

          detailTitle.textContent = treeData.title || item.title || 'DOM Structure';
          detailMeta.textContent = item.url || '';
          nodeCountBadge.textContent = 'Tree Loaded';

          treeViewer.innerHTML = '';
          treeViewer.appendChild(createTreeNodeElement(treeData, true));
        } catch (err) {
          treeViewer.textContent = `Failed to load DOM tree report: ${err.message}`;
        }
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

  expandAllBtn.addEventListener('click', () => {
    document.querySelectorAll('.tree-node.collapsed').forEach(node => {
      node.classList.remove('collapsed');
      const toggle = node.querySelector('.tree-toggle');
      if (toggle && toggle.textContent === '▶') toggle.textContent = '▼';
    });
  });

  collapseAllBtn.addEventListener('click', () => {
    document.querySelectorAll('.tree-node').forEach(node => {
      if (!node.classList.contains('tree-root')) {
        node.classList.add('collapsed');
        const toggle = node.querySelector('.tree-toggle');
        if (toggle && toggle.textContent === '▼') toggle.textContent = '▶';
      }
    });
  });

  copyJsonBtn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(currentRawJson);
      copyJsonBtn.textContent = 'Copied JSON';
      setTimeout(() => { copyJsonBtn.textContent = 'Copy Raw JSON'; }, 1200);
    } catch {
      copyJsonBtn.textContent = 'Copy failed';
      setTimeout(() => { copyJsonBtn.textContent = 'Copy Raw JSON'; }, 1200);
    }
  });

  renderList();
}

function buildTopNav() {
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

buildTopNav();

init().catch(async (err) => {
  console.warn("DOM Tree init failed, attempting one final fallback reload...", err);
  await new Promise(r => setTimeout(r, 1000));
  
  init().catch((finalErr) => {
    const treeViewer = document.getElementById('treeViewer');
    if (treeViewer) {
      treeViewer.textContent = `Could not load DOM tree explorer: ${finalErr.message}`;
    }
  });
});
