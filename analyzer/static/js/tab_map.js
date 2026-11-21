
// 1. Universal Navigation Builder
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

// 2. Helpers
function getJobId() {
  const params = new URLSearchParams(window.location.search);
  const queryJobId = params.get('job_id');
  if (queryJobId) return queryJobId;
  const match = window.location.pathname.match(/\/jobs\/([^/]+)\/tab_map\.html$/);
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

// 3. Main Init
async function init() {
  buildTopNav();

  const jobId = getJobId();
  const pageList = document.getElementById('pageList');
  const previewArea = document.getElementById('previewArea');
  const detailTitle = document.getElementById('detailTitle');
  const detailMeta = document.getElementById('detailMeta');
  const searchInput = document.getElementById('searchInput');
  const clearFilterBtn = document.getElementById('clearFilterBtn');
  const previewViewBtn = document.getElementById('previewViewBtn');
  const tabMapViewBtn = document.getElementById('tabMapViewBtn');
  const openFullBtn = document.getElementById('openFullBtn');
  const lightbox = document.getElementById('lightbox');
  const lightboxImage = document.getElementById('lightboxImage');
  const lightboxClose = document.getElementById('lightboxClose');

  if (!jobId) {
    pageList.innerHTML = '<div class="empty">No job id found in URL.</div>';
    previewArea.innerHTML = '<div class="preview-empty">No job context available.</div>';
    return;
  }

  let manifest = [];
  try {
    manifest = await loadJson(`/jobs/${jobId}/tab-map/manifest.json`);
  } catch (error) {
    pageList.innerHTML = '<div class="empty">No visual explorer pages found.</div>';
    previewArea.innerHTML = '<div class="error-box">No visual explorer manifest found yet.</div>';
    return;
  }

  if (!Array.isArray(manifest) || !manifest.length) {
    pageList.innerHTML = '<div class="empty">No visual explorer pages found.</div>';
    previewArea.innerHTML = '<div class="preview-empty">No visual explorer data available.</div>';
    return;
  }

  let filtered = [...manifest];
  let activeItem = null;
  let currentView = 'tab-map';

  function openLightbox(src) {
    if (!src) return;
    lightboxImage.src = src;
    lightbox.classList.add('open');
    lightbox.setAttribute('aria-hidden', 'false');
  }

  function closeLightbox() {
    lightbox.classList.remove('open');
    lightbox.setAttribute('aria-hidden', 'true');
    lightboxImage.src = '';
  }

  function setActiveView(view) {
    currentView = view;
    previewViewBtn.classList.toggle('is-active', currentView === 'preview');
    tabMapViewBtn.classList.toggle('is-active', currentView === 'tab-map');
    previewViewBtn.setAttribute('aria-pressed', String(currentView === 'preview'));
    tabMapViewBtn.setAttribute('aria-pressed', String(currentView === 'tab-map'));
    if (activeItem) renderPreview(activeItem);
  }

  function imageCandidatesFor(item) {
    const overlayImage = item.image;
    const previewImage = item.preview_image || item.image;

    if (currentView === 'preview') {
      return [
        `/jobs/${jobId}/reports/visual-preview/${previewImage}`,
        `/jobs/${jobId}/visual-preview/${previewImage}`,
        `/jobs/${jobId}/reports/visual-preview/${previewImage}`
      ];
    }

    return [
      `/jobs/${jobId}/reports/tab-map/${overlayImage}`,
      `/jobs/${jobId}/tab-map/${overlayImage}`
    ];
  }

  function attachImageFallback(img, candidates, index = 0) {
    let retryCount = 0;
    const maxRetries = 3;

    img.onerror = () => {
      // 1. Try to reload the exact same image first (absorbs dropped connections)
      if (retryCount < maxRetries) {
        retryCount++;
        console.warn(`[Retry ${retryCount}/${maxRetries}] Image dropped by Supabase, retrying...`);
        // Append a cache-busting timestamp to force the browser/CDN to retry the fetch
        setTimeout(() => {
          img.src = `${candidates[index]}?retry=${Date.now()}`;
        }, 500 * retryCount);
        return;
      }

      // 2. If it still fails after 3 tries, move to the next fallback candidate path
      retryCount = 0; 
      const next = index + 1;
      
      if (next < candidates.length) {
        attachImageFallback(img, candidates, next);
        img.src = candidates[next];
      } else {
        previewArea.innerHTML = '<div class="error-box">Image file could not be loaded for this view.</div>';
        if (openFullBtn) {
            openFullBtn.disabled = true;
            openFullBtn.onclick = null;
        }
      }
    };
  }

  function renderPreview(item) {
    activeItem = item;
    const viewLabel = currentView === 'preview' ? 'Visual preview' : 'Tab map';
    detailTitle.textContent = `${viewLabel}: ${item.title || item.page || 'Page'}`;
    detailMeta.textContent = item.url || '';

    const hasImage = currentView === 'preview'
      ? (item.preview_image || item.image)
      : item.image;

    if (hasImage) {
      const candidates = imageCandidatesFor(item);
      const altText = `${viewLabel} for ${escapeHtml(item.title || item.page || 'page')}`;
      previewArea.innerHTML = `<img id="previewImage" src="${candidates[0]}" alt="${altText}">`;
      const previewImage = document.getElementById('previewImage');
      attachImageFallback(previewImage, candidates, 0);
      previewImage.addEventListener('click', () => openLightbox(previewImage.src));
      openFullBtn.disabled = false;
      openFullBtn.onclick = () => openLightbox(previewImage.src);
    } else if (item.error) {
      previewArea.innerHTML = `<div class="error-box">${escapeHtml(item.error)}</div>`;
      openFullBtn.disabled = true;
      openFullBtn.onclick = null;
    } else {
      previewArea.innerHTML = '<div class="preview-empty">No preview available.</div>';
      openFullBtn.disabled = true;
      openFullBtn.onclick = null;
    }
  }

  function renderList(items) {
    if (!items.length) {
      pageList.innerHTML = '<div class="empty">No pages match the current filter.</div>';
      return;
    }

    pageList.innerHTML = items.map((item, index) => `
          <div class="page-item ${activeItem && activeItem.page === item.page ? 'active' : ''}" data-index="${index}">
            <div class="page-item-title">${escapeHtml(item.title || item.page || 'Untitled page')}</div>
            <div class="page-item-meta">${escapeHtml(item.url || '')}</div>
          </div>
        `).join('');

    [...pageList.querySelectorAll('.page-item')].forEach((el) => {
      el.addEventListener('click', () => {
        const index = Number(el.getAttribute('data-index'));
        renderPreview(items[index]);
        renderList(items);
      });
    });
  }

  function applyFilter() {
    const q = searchInput.value.trim().toLowerCase();
    filtered = manifest.filter((item) => {
      if (!q) return true;
      return [
        item.page,
        item.title,
        item.url,
        item.image,
        item.error
      ].filter(Boolean).join(' ').toLowerCase().includes(q);
    });

    if (!filtered.length) {
      activeItem = null;
      detailTitle.textContent = 'Tab map';
      detailMeta.textContent = '';
      previewArea.innerHTML = '<div class="preview-empty">No visual output matches the current filter.</div>';
      openFullBtn.disabled = true;
      openFullBtn.onclick = null;
      renderList(filtered);
      return;
    }

    if (!activeItem || !filtered.some(item => item.page === activeItem.page)) {
      renderPreview(filtered[0]);
    }
    renderList(filtered);
  }

  previewViewBtn.addEventListener('click', () => setActiveView('preview'));
  tabMapViewBtn.addEventListener('click', () => setActiveView('tab-map'));

  searchInput.addEventListener('input', applyFilter);
  clearFilterBtn.addEventListener('click', () => {
    searchInput.value = '';
    applyFilter();
  });

  lightboxClose.addEventListener('click', closeLightbox);
  lightbox.addEventListener('click', (event) => {
    if (event.target === lightbox) closeLightbox();
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') closeLightbox();
  });

  applyFilter();
}

init();
