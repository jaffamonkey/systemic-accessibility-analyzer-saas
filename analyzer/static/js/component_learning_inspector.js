const DEFAULT_DATA_URL = 'component_learning.json';
let allEntries = [];
let filteredEntries = [];
let activeKey = null;
let currentPage = 1;

const searchInput = document.getElementById('searchInput');
const componentFilter = document.getElementById('componentFilter');
const qualityFilter = document.getElementById('qualityFilter');
const minCountInput = document.getElementById('minCountInput');
const sortSelect = document.getElementById('sortSelect');
const pageSizeSelect = document.getElementById('pageSizeSelect');
const tableBody = document.getElementById('tableBody');
const pageInfo = document.getElementById('pageInfo');
const resultsSummary = document.getElementById('resultsSummary');
const prevPageBtn = document.getElementById('prevPageBtn');
const nextPageBtn = document.getElementById('nextPageBtn');
const sourceInfo = document.getElementById('sourceInfo');

function getUserId() {
  const params = new URLSearchParams(window.location.search);
  return params.get('user_id');
}

function getSupabaseToken() {
  for (let i = 0; i < localStorage.length; i++) {
    const key = localStorage.key(i);
    if (key && key.startsWith('sb-') && key.endsWith('-auth-token')) {
      try {
        const data = JSON.parse(localStorage.getItem(key));
        if (data && data.access_token) return data.access_token;
      } catch (e) { }
    }
  }
  return null;
}

async function apiFetch(url, options = {}) {
  const token = getSupabaseToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return fetch(url, { ...options, headers });
}

async function loadData() {
  const userId = getUserId();

  if (!userId) {
    throw new Error('Missing user_id in URL parameter. Cannot fetch cloud data.');
  }

  const dataUrl = `/api/component-learning?user_id=${encodeURIComponent(userId)}&_t=${Date.now()}`;
  sourceInfo.textContent = 'Source: Cloud Database';

  const response = await apiFetch(dataUrl, { cache: 'no-store' });
  if (!response.ok) throw new Error(`Failed to load data: HTTP ${response.status}`);

  const data = await response.json();
  allEntries = toEntries(data);
  populateComponentFilter();
  renderSummary();
  applyFilters();
  renderDetail();
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function isNoisyPattern(key) {
  const value = String(key || '').toLowerCase();
  return (
    /\d{6,}/.test(value) ||
    value.includes('beacon') ||
    value.includes('batbeacon') ||
    value.includes('tracking') ||
    value.includes('analytics') ||
    value.split('>').length >= 6 ||
    value.includes('nth-child')
  );
}

function getQuality(entry) {
  if (!entry.component) return 'Unassigned';
  if (isNoisyPattern(entry.key)) return 'Likely noisy';
  if ((entry.confidence ?? 0) < 0.4) return 'Low confidence';
  if ((entry.confidence ?? 0) >= 0.8 && (entry.count ?? 0) >= 3) return 'Strong learning';
  return 'Moderate';
}

function getQualityClass(label) {
  if (label === 'Strong learning') return 'good';
  if (label === 'Low confidence' || label === 'Likely noisy') return 'warn';
  if (label === 'Unassigned') return 'bad';
  return 'info';
}

function componentText(value) {
  return value || '—';
}

function toEntries(obj) {
  return Object.entries(obj || {}).map(([key, value]) => ({
    key,
    component: value?.component ?? null,
    confidence: Number(value?.confidence ?? 0),
    count: Number(value?.count ?? 0),
  }));
}

function populateComponentFilter() {
  const current = componentFilter.value;
  const components = [...new Set(allEntries.map(item => item.component).filter(Boolean))].sort();
  componentFilter.innerHTML = '<option value="">All components</option>' +
    components.map(component => `<option value="${escapeHtml(component)}">${escapeHtml(component)}</option>`).join('');
  if (components.includes(current)) componentFilter.value = current;
}

function renderSummary() {
  const nullEntries = allEntries.filter(item => !item.component).length;
  const lowConfidence = allEntries.filter(item => (item.confidence ?? 0) < 0.4).length;
  const noisyEntries = allEntries.filter(item => isNoisyPattern(item.key)).length;
  const distinctComponents = new Set(allEntries.map(item => item.component).filter(Boolean)).size;

  document.getElementById('totalEntries').textContent = allEntries.length;
  document.getElementById('distinctComponents').textContent = distinctComponents;
  document.getElementById('nullEntries').textContent = nullEntries;
  document.getElementById('lowConfidence').textContent = lowConfidence;
  document.getElementById('noisyEntries').textContent = noisyEntries;
}

function matchesQuality(entry, quality) {
  if (!quality) return true;
  if (quality === 'unassigned') return !entry.component;
  if (quality === 'low') return (entry.confidence ?? 0) < 0.4;
  if (quality === 'noisy') return isNoisyPattern(entry.key);
  if (quality === 'strong') return (entry.confidence ?? 0) >= 0.8 && (entry.count ?? 0) >= 3;
  return true;
}

function sortEntries(entries, mode) {
  const copy = [...entries];
  copy.sort((a, b) => {
    if (mode === 'count_desc') return (b.count ?? 0) - (a.count ?? 0) || a.key.localeCompare(b.key);
    if (mode === 'confidence_asc') return (a.confidence ?? 0) - (b.confidence ?? 0) || a.key.localeCompare(b.key);
    if (mode === 'confidence_desc') return (b.confidence ?? 0) - (a.confidence ?? 0) || a.key.localeCompare(b.key);
    if (mode === 'component_asc') return componentText(a.component).localeCompare(componentText(b.component)) || a.key.localeCompare(b.key);
    return a.key.localeCompare(b.key);
  });
  return copy;
}

function applyFilters() {
  const q = searchInput.value.trim().toLowerCase();
  const component = componentFilter.value;
  const quality = qualityFilter.value;
  const minCount = Number(minCountInput.value || 0);

  filteredEntries = allEntries.filter(entry => {
    const haystack = [entry.key, entry.component].filter(Boolean).join(' ').toLowerCase();
    return (
      (!q || haystack.includes(q)) &&
      (!component || entry.component === component) &&
      matchesQuality(entry, quality) &&
      (entry.count ?? 0) >= minCount
    );
  });

  filteredEntries = sortEntries(filteredEntries, sortSelect.value);
  currentPage = 1;
  renderTable();
}

function getPageItems() {
  const pageSize = Number(pageSizeSelect.value);
  const start = (currentPage - 1) * pageSize;
  return filteredEntries.slice(start, start + pageSize);
}

function renderTable() {
  const items = getPageItems();
  const pageSize = Number(pageSizeSelect.value);
  const totalPages = Math.max(1, Math.ceil(filteredEntries.length / pageSize));
  if (currentPage > totalPages) currentPage = totalPages;

  tableBody.innerHTML = items.map(item => {
    const quality = getQuality(item);
    return `
          <tr data-key="${escapeHtml(item.key)}" class="${activeKey === item.key ? 'active' : ''}">
            <td class="key">${escapeHtml(item.key)}</td>
            <td>${escapeHtml(componentText(item.component))}</td>
            <td>${Number(item.confidence ?? 0).toFixed(2)}</td>
            <td>${item.count ?? 0}</td>
            <td><span class="badge ${getQualityClass(quality)}">${escapeHtml(quality)}</span></td>
          </tr>
        `;
  }).join('');

  if (!items.length) {
    tableBody.innerHTML = `
          <tr>
            <td colspan="5">
              <div class="muted-box" style="min-height:120px;">No entries match the current filters.</div>
            </td>
          </tr>
        `;
  }

  [...tableBody.querySelectorAll('tr[data-key]')].forEach(row => {
    row.addEventListener('click', () => {
      activeKey = row.getAttribute('data-key');
      renderTable();
      renderDetail();
    });
  });

  resultsSummary.textContent = `${filteredEntries.length} visible entr${filteredEntries.length === 1 ? 'y' : 'ies'}`;
  pageInfo.textContent = `Page ${currentPage} of ${totalPages}`;
  prevPageBtn.disabled = currentPage <= 1;
  nextPageBtn.disabled = currentPage >= totalPages;
}

function renderDetail() {
  const detailEmpty = document.getElementById('detailEmpty');
  const detailContent = document.getElementById('detailContent');
  const entry = allEntries.find(item => item.key === activeKey);

  if (!entry) {
    detailEmpty.hidden = false;
    detailContent.hidden = true;
    return;
  }

  const quality = getQuality(entry);
  document.getElementById('detailKey').textContent = entry.key;
  document.getElementById('detailComponent').textContent = componentText(entry.component);
  document.getElementById('detailMeta').textContent = `Confidence ${entry.confidence.toFixed(2)} · Seen ${entry.count} time${entry.count === 1 ? '' : 's'}`;
  document.getElementById('detailQuality').innerHTML = `
        <span class="badge ${getQualityClass(quality)}">${escapeHtml(quality)}</span>
        ${isNoisyPattern(entry.key) ? '<div class="small" style="margin-top:8px;">Pattern looks dynamic or tracking-like, which may reduce dedupe value.</div>' : ''}
      `;

  let suggestion = 'Review whether this mapping still looks useful for clustering and component inference.';
  if (!entry.component) suggestion = 'Good candidate for manual review or deletion if it is clearly junk.';
  else if (isNoisyPattern(entry.key)) suggestion = 'Consider excluding or normalizing this pattern more aggressively before trusting the learned mapping.';
  else if (entry.confidence < 0.4) suggestion = 'Low confidence suggests weak evidence. Check whether it is over-specific, noisy, or wrongly assigned.';
  else if (entry.confidence >= 0.8 && entry.count >= 3) suggestion = 'Looks like a strong learned mapping worth preserving, but still review for overfitting.';
  document.getElementById('detailSuggestion').textContent = suggestion;

  detailEmpty.hidden = true;
  detailContent.hidden = false;
}

function toggleChip(quality) {
  const active = qualityFilter.value === quality;
  qualityFilter.value = active ? '' : quality;
  document.querySelectorAll('.chip').forEach(chip => {
    chip.classList.toggle('active', chip.dataset.chip === quality && !active);
  });
  applyFilters();
}

function downloadJson() {
  const raw = {};
  allEntries.forEach(entry => {
    raw[entry.key] = {
      component: entry.component,
      confidence: entry.confidence,
      count: entry.count,
    };
  });

  const blob = new Blob([JSON.stringify(raw, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'component_learning_backup.json';
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function wireEvents() {
  [searchInput, componentFilter, qualityFilter, minCountInput, sortSelect, pageSizeSelect].forEach(el => {
    el.addEventListener('input', applyFilters);
    el.addEventListener('change', applyFilters);
  });
  prevPageBtn.addEventListener('click', () => {
    currentPage = Math.max(1, currentPage - 1);
    renderTable();
  });
  nextPageBtn.addEventListener('click', () => {
    const totalPages = Math.max(1, Math.ceil(filteredEntries.length / Number(pageSizeSelect.value)));
    currentPage = Math.min(totalPages, currentPage + 1);
    renderTable();
  });
  document.querySelectorAll('.chip').forEach(chip => {
    chip.addEventListener('click', () => toggleChip(chip.dataset.chip));
  });

  document.getElementById('reloadBtn').addEventListener('click', async () => {
    activeKey = null;
    await initialise();
  });
  document.getElementById('downloadBtn').addEventListener('click', downloadJson);

  ['assignBtn', 'clearBtn', 'deleteBtn'].forEach(id => {
    const btn = document.getElementById(id);
    if (btn) {
      btn.addEventListener('click', () => {
        alert('This is the read-only Inspector. Please open the Learning Editor to make manual changes.');
      });
    }
  });
}

async function initialise() {
  try {
    await loadData();
  } catch (error) {
    console.error('Failed to load component learning data:', error);
    const layout = document.querySelector('.layout');
    if (layout) {
      layout.innerHTML = `<section class="panel" style="grid-column:1 / -1;"><div class="panel-head">Load error</div><div class="panel-body"><div class="status-note warn">Could not load component learning data. ${escapeHtml(error.message)}</div></div></section>`;
    }
  }
}

wireEvents();
initialise();