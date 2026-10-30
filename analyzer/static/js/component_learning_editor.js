let allEntries = [], filteredEntries = [], activeKey = null, currentPage = 1, originalData = {}, currentData = {}, fileHandle = null, isDirty = false;
const searchInput = document.getElementById('searchInput'), componentFilter = document.getElementById('componentFilter'), qualityFilter = document.getElementById('qualityFilter'), minCountInput = document.getElementById('minCountInput'), sortSelect = document.getElementById('sortSelect'), pageSizeSelect = document.getElementById('pageSizeSelect'), tableBody = document.getElementById('tableBody'), pageInfo = document.getElementById('pageInfo'), resultsSummary = document.getElementById('resultsSummary'), prevPageBtn = document.getElementById('prevPageBtn'), nextPageBtn = document.getElementById('nextPageBtn'), sourceInfo = document.getElementById('sourceInfo'), saveBtn = document.getElementById('saveBtn'), statusBox = document.getElementById('statusBox');

// Create or reference an inline status span next to saveBtn in the header
let saveHeaderStatus = document.getElementById('saveHeaderStatus');
if (!saveHeaderStatus && saveBtn && saveBtn.parentNode) {
  saveHeaderStatus = document.createElement('span');
  saveHeaderStatus.id = 'saveHeaderStatus';
  saveHeaderStatus.style.cssText = 'margin-left: 10px; font-size: 0.85rem; font-weight: 500; display: inline-flex; align-items: center;';
  saveBtn.parentNode.insertBefore(saveHeaderStatus, saveBtn.nextSibling);
}

function setSaveHeaderStatus(message, kind = 'info') {
  if (!saveHeaderStatus) return;
  saveHeaderStatus.textContent = message;
  saveHeaderStatus.style.color = kind === 'warn' ? '#d97706' : kind === 'error' ? '#dc2626' : '#2563eb';
}

function setStatus(message, kind = 'info') { statusBox.className = `status-note ${kind}`; statusBox.textContent = message; }
function updateSaveButton() { saveBtn.disabled = !isDirty || !currentData || Object.keys(currentData).length === 0; }
function markDirty() { isDirty = true; updateSaveButton(); setStatus('Unsaved changes present. Download a backup or save to your local JSON file.', 'warn'); }
function clearDirty() { isDirty = false; updateSaveButton(); setStatus('Changes saved successfully.', 'info'); }
function getDataUrl() { const params = new URLSearchParams(window.location.search); return params.get('data') || 'component_learning.json'; }
function escapeHtml(value) { return String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;'); }
function isNoisyPattern(key) { const value = String(key || '').toLowerCase(); return (/\d{6,}/.test(value) || value.includes('beacon') || value.includes('batbeacon') || value.includes('tracking') || value.includes('analytics') || value.split('>').length >= 6 || value.includes('nth-child')); }
function getQuality(entry) { if (!entry.component) return 'Unassigned'; if (isNoisyPattern(entry.key)) return 'Likely noisy'; if ((entry.confidence ?? 0) < 0.4) return 'Low confidence'; if ((entry.confidence ?? 0) >= 0.8 && (entry.count ?? 0) >= 3) return 'Strong learning'; return 'Moderate'; }
function getQualityClass(label) { if (label === 'Strong learning') return 'good'; if (label === 'Low confidence' || label === 'Likely noisy') return 'warn'; if (label === 'Unassigned') return 'bad'; return 'info'; }
function componentText(value) { return value || '—'; }
function deepClone(obj) { return JSON.parse(JSON.stringify(obj || {})); }
function toEntries(obj) { return Object.entries(obj || {}).map(([key, value]) => ({ key, component: value?.component ?? null, confidence: Number(value?.confidence ?? 0), count: Number(value?.count ?? 0) })); }
function syncEntriesFromCurrentData() { allEntries = toEntries(currentData); populateComponentFilter(); renderSummary(); applyFilters(); renderDetail(); }
function populateComponentFilter() { const current = componentFilter.value; const components = [...new Set(allEntries.map(item => item.component).filter(Boolean))].sort(); componentFilter.innerHTML = '<option value="">All components</option>' + components.map(component => `<option value="${escapeHtml(component)}">${escapeHtml(component)}</option>`).join(''); if (components.includes(current)) componentFilter.value = current; }
function renderSummary() {
  const nullEntries = allEntries.filter(item => !item.component).length,
    lowConfidence = allEntries.filter(item => (item.confidence ?? 0) < 0.4).length,
    noisyEntries = allEntries.filter(item => isNoisyPattern(item.key)).length,
    distinctComponents = new Set(allEntries.map(item => item.component).filter(Boolean)).size;

  document.getElementById('totalEntries').textContent = allEntries.length;
  document.getElementById('distinctComponents').textContent = distinctComponents;
  document.getElementById('nullEntries').textContent = nullEntries;
  document.getElementById('lowConfidence').textContent = lowConfidence;
  document.getElementById('noisyEntries').textContent = noisyEntries;

  // Update purge button counters
  document.getElementById('countUnassigned').textContent = nullEntries;
}
function matchesQuality(entry, quality) { if (!quality) return true; if (quality === 'unassigned') return !entry.component; if (quality === 'low') return (entry.confidence ?? 0) < 0.4; if (quality === 'noisy') return isNoisyPattern(entry.key); if (quality === 'strong') return (entry.confidence ?? 0) >= 0.8 && (entry.count ?? 0) >= 3; return true; }
function sortEntries(entries, mode) { const copy = [...entries]; copy.sort((a, b) => { if (mode === 'count_desc') return (b.count ?? 0) - (a.count ?? 0) || a.key.localeCompare(b.key); if (mode === 'confidence_asc') return (a.confidence ?? 0) - (b.confidence ?? 0) || a.key.localeCompare(b.key); if (mode === 'confidence_desc') return (b.confidence ?? 0) - (a.confidence ?? 0) || a.key.localeCompare(b.key); if (mode === 'component_asc') return componentText(a.component).localeCompare(componentText(b.component)) || a.key.localeCompare(b.key); return a.key.localeCompare(b.key); }); return copy; }
function applyFilters() { const q = searchInput.value.trim().toLowerCase(), component = componentFilter.value, quality = qualityFilter.value, minCount = Number(minCountInput.value || 0); filteredEntries = allEntries.filter(entry => { const haystack = [entry.key, entry.component].filter(Boolean).join(' ').toLowerCase(); return ((!q || haystack.includes(q)) && (!component || entry.component === component) && matchesQuality(entry, quality) && (entry.count ?? 0) >= minCount); }); filteredEntries = sortEntries(filteredEntries, sortSelect.value); currentPage = 1; renderTable(); }
function getPageItems() { const pageSize = Number(pageSizeSelect.value), start = (currentPage - 1) * pageSize; return filteredEntries.slice(start, start + pageSize); }
function renderTable() { const items = getPageItems(), pageSize = Number(pageSizeSelect.value), totalPages = Math.max(1, Math.ceil(filteredEntries.length / pageSize)); if (currentPage > totalPages) currentPage = totalPages; tableBody.innerHTML = items.map(item => { const quality = getQuality(item); return `<tr data-key="${escapeHtml(item.key)}" class="${activeKey === item.key ? 'active' : ''}"><td class="key">${escapeHtml(item.key)}</td><td>${escapeHtml(componentText(item.component))}</td><td>${Number(item.confidence ?? 0).toFixed(2)}</td><td>${item.count ?? 0}</td><td><span class="badge ${getQualityClass(quality)}">${escapeHtml(quality)}</span></td></tr>`; }).join(''); if (!items.length) { tableBody.innerHTML = `<tr><td colspan="5"><div class="muted-box" style="min-height:120px;">No entries match the current filters.</div></td></tr>`; } [...tableBody.querySelectorAll('tr[data-key]')].forEach(row => { row.addEventListener('click', () => { activeKey = row.getAttribute('data-key'); renderTable(); renderDetail(); }); }); resultsSummary.textContent = `${filteredEntries.length} visible entr${filteredEntries.length === 1 ? 'y' : 'ies'}`; pageInfo.textContent = `Page ${currentPage} of ${totalPages}`; prevPageBtn.disabled = currentPage <= 1; nextPageBtn.disabled = currentPage >= totalPages; }
function renderDetail() { const detailEmpty = document.getElementById('detailEmpty'), detailContent = document.getElementById('detailContent'), entry = allEntries.find(item => item.key === activeKey); if (!entry) { detailEmpty.hidden = false; detailContent.hidden = true; return; } const quality = getQuality(entry); document.getElementById('detailKey').textContent = entry.key; document.getElementById('detailComponent').textContent = componentText(entry.component); document.getElementById('detailMeta').textContent = `Confidence ${entry.confidence.toFixed(2)} · Seen ${entry.count} time${entry.count === 1 ? '' : 's'}`; document.getElementById('detailQuality').innerHTML = `<span class="badge ${getQualityClass(quality)}">${escapeHtml(quality)}</span>${isNoisyPattern(entry.key) ? '<div class="small" style="margin-top:8px;">Pattern looks dynamic or tracking-like, which may reduce dedupe value.</div>' : ''}`; let suggestion = 'Review whether this mapping still looks useful for clustering and component inference.'; if (!entry.component) suggestion = 'Good candidate for manual review or deletion if it is clearly junk.'; else if (isNoisyPattern(entry.key)) suggestion = 'Consider excluding or normalizing this pattern more aggressively before trusting the learned mapping.'; else if (entry.confidence < 0.4) suggestion = 'Low confidence suggests weak evidence. Check whether it is over-specific, noisy, or wrongly assigned.'; else if (entry.confidence >= 0.8 && entry.count >= 3) suggestion = 'Looks like a strong learned mapping worth preserving, but still review for overfitting.'; document.getElementById('detailSuggestion').textContent = suggestion; detailEmpty.hidden = true; detailContent.hidden = false; }
function toggleChip(quality) { const active = qualityFilter.value === quality; qualityFilter.value = active ? '' : quality; document.querySelectorAll('.chip').forEach(chip => { chip.classList.toggle('active', chip.dataset.chip === quality && !active); }); applyFilters(); }
function downloadBlob(filename, text) { const blob = new Blob([text], { type: 'application/json' }); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = filename; document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url); }
function currentJsonText() { return JSON.stringify(currentData, null, 2); }
function downloadJson() { downloadBlob('component_learning_backup.json', currentJsonText()); }
async function ensureBackupDownload() { const stamp = new Date().toISOString().replace(/[:.]/g, '-'); downloadBlob(`component_learning_backup_${stamp}.json`, currentJsonText()); }
function updateEntry(key, updater) { if (!currentData[key]) return; updater(currentData[key]); syncEntriesFromCurrentData(); markDirty(); }
function deleteEntry(key) { delete currentData[key]; if (activeKey === key) activeKey = null; syncEntriesFromCurrentData(); markDirty(); }
function openAssignModal() { const entry = allEntries.find(item => item.key === activeKey); if (!entry) return; document.getElementById('assignInput').value = entry.component || ''; document.getElementById('assignModal').classList.add('open'); document.getElementById('assignInput').focus(); }
function closeAssignModal() { document.getElementById('assignModal').classList.remove('open'); }
function getUserId() {
  return new URLSearchParams(window.location.search).get('user_id');
}

async function loadFromUrl() {
  const userId = getUserId();
  if (!userId) throw new Error("Missing user_id in URL parameter.");

  // Add a dynamic timestamp parameter to guarantee the browser never caches the response
  const dataUrl = `/api/component-learning?user_id=${userId}&_t=${Date.now()}`;
  const response = await fetch(dataUrl, { cache: 'no-store' });
  if (!response.ok) throw new Error(`Failed to load data: HTTP ${response.status}`);

  const data = await response.json();
  originalData = deepClone(data);
  currentData = deepClone(data);
  allEntries = toEntries(currentData);

  sourceInfo.textContent = `Source: Cloud Database`;
  populateComponentFilter();
  renderSummary();
  applyFilters();
  renderDetail();
  isDirty = false;
  updateSaveButton();
  setStatus('Connected to cloud knowledge base. Editing enabled.', 'info');
}

async function executeKeyPurge(keysToPurge, description) {
  const userId = getUserId();
  if (!userId || keysToPurge.length === 0) {
    setStatus(`No entries found to purge for: ${description}`, 'info');
    return;
  }

  if (!confirm(`Are you sure you want to delete ${keysToPurge.length} entry/entries (${description})?`)) {
    return;
  }

  setStatus(`Purging ${keysToPurge.length} entries (${description})...`, 'info');

  try {
    const response = await fetch('/api/learn-component/bulk-delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: userId,
        patterns: keysToPurge
      })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || `Purge failed with HTTP ${response.status}`);
    }

    const result = await response.json();
    setStatus(result.message || 'Purge successful!', 'info');

    // Instantly reload fresh state from Supabase
    await loadFromUrl();
  } catch (error) {
    console.error('Purge failed:', error);
    setStatus(`Purge failed: ${error.message}`, 'error');
  }
}

// Wire your purge buttons to use the precise frontend filters:
document.getElementById('purgeUnassignedBtn').addEventListener('click', () => {
  const keys = allEntries.filter(item => !item.component).map(e => e.key);
  executeKeyPurge(keys, 'unassigned entries');
});

document.getElementById('purgeLowConfBtn').addEventListener('click', () => {
  const keys = allEntries.filter(item => (item.confidence ?? 0) < 0.4).map(e => e.key);
  executeKeyPurge(keys, 'low confidence entries');
});

document.getElementById('purgeNoisyBtn').addEventListener('click', () => {
  const keys = allEntries.filter(item => isNoisyPattern(item.key)).map(e => e.key);
  executeKeyPurge(keys, 'noisy patterns');
});

document.getElementById('purgeFilteredBtn').addEventListener('click', () => {
  const keys = filteredEntries.map(e => e.key);
  executeKeyPurge(keys, 'currently filtered entries');
});

async function executeFilteredPurge(keysToPurge) {
  const userId = getUserId();
  if (!userId) return;

  if (!confirm(`Are you sure you want to delete ${keysToPurge.length} currently filtered entry/entries?`)) {
    return;
  }

  setStatus(`Purging ${keysToPurge.length} filtered entries...`, 'info');

  try {
    const response = await fetch('/api/learn-component/bulk-delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: userId,
        action: 'patterns',
        patterns: keysToPurge
      })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || `Purge failed with HTTP ${response.status}`);
    }

    const result = await response.json();
    setStatus(result.message || 'Purge successful!', 'info');
    await loadFromUrl();
  } catch (error) {
    console.error('Filtered purge failed:', error);
    setStatus(`Purge failed: ${error.message}`, 'error');
  }
}

// Wire these directly to your server-side purge actions:
document.getElementById('purgeUnassignedBtn').addEventListener('click', () => {
  executeServerPurge('unassigned', 'unassigned entries');
});

document.getElementById('purgeLowConfBtn').addEventListener('click', () => {
  executeServerPurge('low_confidence', 'low confidence entries');
});

document.getElementById('purgeNoisyBtn').addEventListener('click', () => {
  executeServerPurge('noisy', 'likely noisy patterns');
});

document.getElementById('purgeFilteredBtn').addEventListener('click', () => {
  const visibleKeys = filteredEntries.map(e => e.key);
  if (visibleKeys.length === 0) {
    setStatus('No filtered entries to purge.', 'info');
    return;
  }
  executeFilteredPurge(visibleKeys);
});

async function saveChanges() {
  if (!isDirty) return;
  const userId = getUserId();
  if (!userId) return;

  setStatus('Saving changes to cloud...', 'info');

  try {
    const originalKeys = Object.keys(originalData);
    const currentKeys = new Set(Object.keys(currentData));

    // 1. Gather all removed keys (from single deletes or purges) and send via POST
    const keysToDelete = originalKeys.filter(key => !currentKeys.has(key));
    if (keysToDelete.length > 0) {
      const delResponse = await fetch('/api/learn-component/bulk-delete', {
        method: 'POST', // POST guarantees the body is preserved by Railway's proxy
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          patterns: keysToDelete
        })
      });
      if (!delResponse.ok) {
        const err = await delResponse.json().catch(() => ({}));
        throw new Error(err.detail || `Delete failed with HTTP ${delResponse.status}`);
      }
    }

    // 2. Send upsert requests for modified or remaining entries
    for (const [key, value] of Object.entries(currentData)) {
      if (JSON.stringify(value) !== JSON.stringify(originalData[key])) {
        const response = await fetch('/api/learn-component', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            user_id: userId,
            pattern: key,
            component: value.component !== undefined ? value.component : null,
            confidence: value.confidence ?? 0.5,
            count: value.count ?? 1
          })
        });

        if (!response.ok) {
          const err = await response.json().catch(() => ({}));
          throw new Error(err.detail || `Save failed with HTTP ${response.status}`);
        }
      }
    }

    originalData = deepClone(currentData);
    clearDirty();
    setStatus('Changes saved successfully to database.', 'info');

    // Refresh the table and summary metrics immediately
    await loadFromUrl();
  } catch (error) {
    console.error('Save operation failed:', error);
    setStatus(`Save failed: ${error.message}`, 'error');
  }
}

function wireEvents() {
  [searchInput, componentFilter, qualityFilter, minCountInput, sortSelect, pageSizeSelect].forEach(el => { el.addEventListener('input', applyFilters); el.addEventListener('change', applyFilters); });
  prevPageBtn.addEventListener('click', () => { currentPage = Math.max(1, currentPage - 1); renderTable(); });
  nextPageBtn.addEventListener('click', () => { const totalPages = Math.max(1, Math.ceil(filteredEntries.length / Number(pageSizeSelect.value))); currentPage = Math.min(totalPages, currentPage + 1); renderTable(); });
  document.querySelectorAll('.chip').forEach(chip => { chip.addEventListener('click', () => toggleChip(chip.dataset.chip)); });
  document.getElementById('reloadBtn').addEventListener('click', initialise);
  document.getElementById('downloadBtn').addEventListener('click', downloadJson);
  document.getElementById('saveBtn').addEventListener('click', saveChanges);
  document.getElementById('assignBtn').addEventListener('click', openAssignModal);
  document.getElementById('clearBtn').addEventListener('click', () => { if (!activeKey) return; updateEntry(activeKey, entry => { entry.component = null; entry.confidence = Math.min(entry.confidence ?? 0, 0.25); }); });
  document.getElementById('deleteBtn').addEventListener('click', () => { if (!activeKey) return; if (confirm('Delete this learning entry?')) deleteEntry(activeKey); });
  document.getElementById('assignCancelBtn').addEventListener('click', closeAssignModal);
  document.getElementById('assignConfirmBtn').addEventListener('click', () => { const value = document.getElementById('assignInput').value.trim(); if (!activeKey) return; updateEntry(activeKey, entry => { entry.component = value || null; entry.confidence = value ? Math.max(entry.confidence ?? 0, 0.8) : Math.min(entry.confidence ?? 0, 0.25); }); closeAssignModal(); });
  document.getElementById('assignModal').addEventListener('click', (event) => { if (event.target.id === 'assignModal') closeAssignModal(); });
  window.addEventListener('beforeunload', (event) => { if (!isDirty) return; event.preventDefault(); event.returnValue = ''; });
}

async function initialise() {
  try {
    await loadFromUrl();
  } catch (error) {
    document.querySelector('.layout').innerHTML = `<section class="panel" style="grid-column:1 / -1;"><div class="panel-head">Load error</div><div class="panel-body"><div class="status-note warn">Could not load component learning data. ${escapeHtml(error.message)}</div></div></section>`;
    setStatus('Failed to connect to cloud database.', 'error');
  }
}
wireEvents();
initialise();