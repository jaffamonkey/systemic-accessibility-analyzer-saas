const SUPABASE_URL = 'https://egkooimzwjfgetyewgsy.supabase.co';
const SUPABASE_ANON_KEY = 'sb_publishable__gQYLX8j5qGfieJkT86PiA_vF8GQd2Y';
const supabaseClient = supabase.createClient(SUPABASE_URL, SUPABASE_ANON_KEY);

let currentUserTier = 'free';

// Check URL hash immediately on load for recovery mode
if (window.location.hash && window.location.hash.includes('type=recovery')) {
  document.getElementById("password-update-section").style.display = "block";
}

// Catch recovery state via auth listener
supabaseClient.auth.onAuthStateChange(async (event, session) => {
  if (event === "PASSWORD_RECOVERY") {
    document.getElementById("password-update-section").style.display = "block";
  }
  if (session && session.access_token) {
    document.cookie = `sb-access-token=${session.access_token}; path=/; secure; samesite=lax`;
  } else if (event === "SIGNED_OUT") {
    document.cookie = `sb-access-token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 UTC;`;
  }
});

// Toggle open the password update form
document.getElementById('togglePasswordBtn').addEventListener('click', () => {
  const section = document.getElementById("password-update-section");
  section.style.display = section.style.display === "none" ? "block" : "none";
});

// Cancel button hides the form
document.getElementById('cancelPasswordBtn').addEventListener('click', () => {
  document.getElementById("password-update-section").style.display = "none";
  document.getElementById("new-password-input").value = "";
});

// Save the new password directly
document.getElementById('savePasswordBtn').addEventListener('click', async () => {
  const newPasswordInput = document.getElementById("new-password-input");
  const newPassword = newPasswordInput ? newPasswordInput.value.trim() : "";

  if (!newPassword || newPassword.length < 6) {
    alert("Please enter a valid password (at least 6 characters).");
    return;
  }

  const { error } = await supabaseClient.auth.updateUser({
    password: newPassword
  });

  if (error) {
    alert("Error updating password: " + error.message);
  } else {
    alert("Password updated successfully!");
    document.getElementById("password-update-section").style.display = "none";
    newPasswordInput.value = "";
    window.location.hash = '';
  }
});

// Logout listener
document.getElementById('logoutBtn').addEventListener('click', async () => {
  await supabaseClient.auth.signOut();
  window.location.href = '/login.html';
});

// 1. Check Authentication & Subscription Tier
async function checkAuth() {
  const { data: { session } } = await supabaseClient.auth.getSession();

  if (!session) {
    window.location.href = '/login.html';
    return;
  }

  document.cookie = `sb-access-token=${session.access_token}; path=/; secure; samesite=lax`;

  // Show admin panel and buttons
  document.getElementById('adminPanel').style.display = 'block';
  document.getElementById('logoutBtn').style.display = 'block';
  document.getElementById('togglePasswordBtn').style.display = 'block';

  // Fetch or auto-heal profile tier
  try {
    let { data: profile, error } = await supabaseClient
      .from('profiles')
      .select('subscription_tier')
      .eq('id', session.user.id)
      .single();

    if (error || !profile) {
      const { data: newProfile } = await supabaseClient
        .from('profiles')
        .insert({ id: session.user.id, email: session.user.email, subscription_tier: 'free' })
        .select('subscription_tier')
        .single();
      profile = newProfile;
    }

    if (profile) {
      currentUserTier = profile.subscription_tier;
    }
  } catch (err) {
    console.warn('Tier check fallback to free:', err);
    currentUserTier = 'free';
  }

  const urlLimitHint = document.getElementById('urlLimitHint');
  const userId = session.user.id;

  // Populate & reveal Learning Inspector
  const inspectorLink = document.getElementById('inspectorLink');
  inspectorLink.href = `/component_learning_inspector.html?user_id=${userId}`;
  inspectorLink.style.display = 'inline-flex';

  if (currentUserTier === 'lifetime') {
    document.getElementById('subscriberBadge').style.display = 'block';
    document.getElementById('upgradeBanner').style.display = 'none';
    urlLimitHint.innerText = 'Enter one URL per line (Maximum 30 URLs for lifetime subscribers).';

    // Populate & reveal API Docs & Editor links
    const swaggerLink = document.getElementById('swaggerLink');
    swaggerLink.href = `/docs?user_id=${userId}`;
    swaggerLink.style.display = 'inline-flex';

    const editorLink = document.getElementById('editorLink');
    editorLink.href = `/component_learning_editor.html?user_id=${userId}`;
    editorLink.style.display = 'inline-flex';
  } else {
    document.getElementById('upgradeBanner').style.display = 'flex';
    document.getElementById('subscriberBadge').style.display = 'none';
    urlLimitHint.innerText = 'Enter one URL per line (Maximum 5 URLs with free tier).';
  }

  loadRecentJobs();
}

async function getAuthHeaders() {
  const { data: { session } } = await supabaseClient.auth.getSession();
  if (session && session.access_token) {
    return { 'Authorization': `Bearer ${session.access_token}` };
  }
  return {};
}

// 2. Load Recent Jobs & Enforce Free Tier Limits
async function loadRecentJobs() {
  try {
    const { data: { session } } = await supabaseClient.auth.getSession();
    if (!session) return;

    const tbody = document.getElementById('jobsTableBody');
    const submitBtn = document.getElementById('submit_job');
    const statusEl = document.getElementById('formStatus');

    const headers = await getAuthHeaders();
    const response = await fetch(`/api/user-jobs/${session.user.id}`, { headers });
    const data = await response.json();
    const jobs = data.jobs || [];

    // Free tier restriction: max 1 active job
    if (currentUserTier === 'free' && jobs.length >= 1) {
      submitBtn.disabled = true;
      statusEl.innerText = "Free tier limit: You have an active audit. Delete your existing audit below to run a new one.";
      statusEl.style.color = "#92400e";
    } else {
      submitBtn.disabled = false;
      statusEl.innerText = "";
    }

    if (jobs.length === 0) {
      // Note: Updated colspan to 5 to account for the new Device column
      tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: #6b7280;">No audits found. Launch a new analysis above!</td></tr>';
      return;
    }

    tbody.innerHTML = jobs.map(job => {
      const date = new Date(job.created_at).toLocaleDateString('en-GB', {
        day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'
      });

      let statusClass = 'status-queued';
      if (job.status === 'completed') statusClass = 'status-completed';
      if (job.status === 'running') statusClass = 'status-running';
      if (job.status === 'failed') statusClass = 'status-failed';

      let reportLink = `<span style="color: #9ca3af; font-size: 0.85rem;">Processing...</span>`;

      if (job.status === 'completed' || job.status === 'failed') {
        // Check the job type to route to the correct UI
        if (job.job_type === 'visual') {
          reportLink = `<a href="/jobs/${job.id}/virtual_screenreader" class="view-btn">Visual Review</a>`;
        } else {
          // Defaults to the standard code check dashboard
          reportLink = `<a href="/jobs/${job.id}/dashboard" class="view-btn">View Dashboard</a>`;
        }
      }

      let downloadBtn = '';
      if (currentUserTier === 'lifetime' && job.status === 'completed') {
        downloadBtn = `<a href="#" onclick="downloadJobReport('${job.id}', this); return false;" class="view-btn" style="background: #f0fdf4; border-color: #bbf7d0; color: #166534; margin-left: 6px; cursor: pointer;">Download</a>`;
      }

      const deleteBtn = `<button onclick="deleteJob('${job.id}', this.closest('tr'), this)" style="background:transparent; border:none; color:#991b1b; cursor:pointer; font-size:0.85rem; margin-left:12px; font-weight: 600;">Delete</button>`;

      // Determine Device Icon (Defaults to desktop)
      const deviceType = (job.device_type || 'desktop').toLowerCase();
      const deviceIcon = deviceType === 'mobile'
        ? `<svg title="Mobile Audit" style="vertical-align: middle; color: #6b7280;" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"></rect><line x1="12" y1="18" x2="12.01" y2="18"></line></svg>`
        : `<svg title="Desktop Audit" style="vertical-align: middle; color: #6b7280;" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"></rect><line x1="8" y1="21" x2="16" y2="21"></line><line x1="12" y1="17" x2="12" y2="21"></line></svg>`;

      return `
            <tr>
              <td>${date}</td>
              <td>${job.id}</td> 
              <td><span class="status-pill ${statusClass}">${job.status}</span></td>
              <td>${reportLink} ${downloadBtn} ${deleteBtn}</td>
              <td style="text-align: center;">${deviceIcon}</td>
            </tr>
          `;
    }).join('');
  } catch (error) {
    console.error('Failed to load jobs:', error);
  }
}

// Notification Banner Helper
function showNotification(message, type = "info") {
  let banner = document.getElementById("ui-notification-banner");
  if (!banner) {
    banner = document.createElement("div");
    banner.id = "ui-notification-banner";
    banner.style.cssText = "position: fixed; bottom: 20px; right: 20px; padding: 12px 20px; background: #333; color: #fff; border-radius: 6px; z-index: 9999; font-size: 14px; transition: opacity 0.3s ease;";
    document.body.appendChild(banner);
  }

  banner.textContent = message;
  banner.style.background = type === "error" ? "#dc2626" : type === "success" ? "#16a34a" : "#2563eb";
  banner.style.opacity = "1";

  setTimeout(() => {
    banner.style.opacity = "0";
  }, 4000);
}


// 3. Delete Job with Notifications & Loading State
window.deleteJob = async function (jobId, rowElement, buttonElement) {
  if (!confirm("Are you sure you want to delete this audit and all its stored files?")) return;

  const originalText = buttonElement ? buttonElement.textContent : "Delete";
  if (buttonElement) {
    buttonElement.disabled = true;
    buttonElement.textContent = "Deleting...";
  }
  if (rowElement) {
    rowElement.style.opacity = "0.5";
    rowElement.style.pointerEvents = "none";
  }

  try {
    const headers = await getAuthHeaders();
    const res = await fetch(`/api/jobs/${jobId}`, {
      method: 'DELETE',
      headers: headers
    });
    if (!res.ok) throw new Error("Backend rejected the delete request");

    if (rowElement) rowElement.remove();
    showNotification("Audit successfully removed.", "success");
    loadRecentJobs();
  } catch (error) {
    console.error('Error deleting job:', error);
    if (rowElement) {
      rowElement.style.opacity = "1";
      rowElement.style.pointerEvents = "auto";
    }
    if (buttonElement) {
      buttonElement.disabled = false;
      buttonElement.textContent = originalText;
    }
    showNotification("Could not delete audit. Please try again.", "error");
  }
};


// 4. Download Job Report with Notifications & Loading State
window.downloadJobReport = async function (jobId, buttonElement) {
  const originalText = buttonElement ? buttonElement.textContent : "Download";
  if (buttonElement) {
    buttonElement.disabled = true;
    buttonElement.textContent = "Preparing...";
  }
  showNotification("Generating report package. Please keep this window open...", "info");

  try {
    const response = await fetch(`/jobs/${jobId}/download`, { method: "GET" });
    if (!response.ok) throw new Error("Server failed to download package.");

    const blob = await response.blob();
    const downloadUrl = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = downloadUrl;
    a.download = `accessibility-audit-${jobId}.zip`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(downloadUrl);

    showNotification("Download complete.", "success");
  } catch (error) {
    console.error("Download error:", error);
    showNotification("Download failed. Please try again.", "error");
  } finally {
    if (buttonElement) {
      buttonElement.disabled = false;
      buttonElement.textContent = originalText;
    }
  }
};

// 4. Form Submission & Tier-based URL Validation
let isSubmitting = false;

document.getElementById('jobForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (isSubmitting) return;
  isSubmitting = true;

  const form = e.target;
  const fd = new FormData(form);
  const statusEl = document.getElementById('formStatus');
  const submitBtn = document.getElementById('submit_job');

  submitBtn.disabled = true;
  submitBtn.innerText = "Submitting...";

  const targetUrlsStr = fd.get("target_urls")?.trim() || "";
  const urlArray = targetUrlsStr.split('\n').map(u => u.trim()).filter(u => u.length > 0);

  const maxAllowedUrls = currentUserTier === 'lifetime' ? 30 : 5;

  if (urlArray.length === 0) {
    statusEl.innerText = "Error: Please enter at least one target URL.";
    statusEl.style.color = "#991b1b";
    submitBtn.disabled = false;
    submitBtn.innerText = "Start Audit";
    isSubmitting = false;
    return;
  }

  if (urlArray.length > maxAllowedUrls) {
    statusEl.innerText = `Error: Maximum of ${maxAllowedUrls} URLs allowed for your tier.`;
    statusEl.style.color = "#991b1b";
    submitBtn.disabled = false;
    submitBtn.innerText = "Start Audit";
    isSubmitting = false;
    return;
  }

  const jobType = document.querySelector('input[name="job_type"]:checked').value;
  const tools = Array.from(document.querySelectorAll('input[name="tools"]:checked')).map(el => el.value);

  // Only enforce the tool selection rule if it's a Code Check
  if (jobType === 'code' && tools.length === 0) {
    statusEl.innerText = "Error: Please select at least one analysis engine.";
    statusEl.style.color = "#991b1b";
    submitBtn.disabled = false;
    submitBtn.innerText = "Start Audit";
    isSubmitting = false;
    return;
  }

  const loginEntryUrl = fd.get("login_entry_url")?.trim() || null;
  const username = fd.get("username")?.trim() || null;
  const password = fd.get("password")?.trim() || null;

  let credentials = null;
  if (username && password) {
    credentials = { username, password };
  }

  const { data: { session } } = await supabaseClient.auth.getSession();

  const jobType = document.querySelector('input[name="job_type"]:checked').value;

  const payload = {
    user_id: session ? session.user.id : null,
    job_name: fd.get("job_name").trim(),
    target_urls: urlArray,
    target_wcag_level: fd.get("target_wcag_level"),
    device_type: fd.get("device_type") || "desktop",
    job_type: jobType,
    tools: tools,
    login_entry_url: loginEntryUrl,
    credentials: credentials
  };

  submitBtn.innerText = "Submitting to worker...";
  statusEl.innerText = "";

  const isStaging = window.location.hostname.includes('staging');
  const isLocal = window.location.hostname.includes('localhost');

  let API_BASE = "https://systemic-accessibility-analyzer-saas-production.up.railway.app";
  if (isStaging) API_BASE = "https://systemic-accessibility-analyzer-saas-staging.up.railway.app";
  if (isLocal) API_BASE = "http://localhost:8000";

  try {
    const res = await fetch(`${API_BASE}/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!res.ok) {
      const errorData = await res.json();
      throw new Error(`Backend rejected data: ${JSON.stringify(errorData.detail || errorData)}`);
    }

    statusEl.innerText = "Success! Job added to queue.";
    statusEl.style.color = "#166534";
    form.reset();
    loadRecentJobs();

    submitBtn.disabled = false;
    submitBtn.innerText = "Start Audit";
    isSubmitting = false;
  } catch (err) {
    statusEl.innerText = String(err);
    statusEl.style.color = "#991b1b";
    submitBtn.disabled = false;
    submitBtn.innerText = "Start Audit";
    isSubmitting = false;
  }
});

// Boot up
checkAuth();
setInterval(loadRecentJobs, 10000);