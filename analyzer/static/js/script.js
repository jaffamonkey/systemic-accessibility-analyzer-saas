/**
 * Systemic Accessibility Analyzer - Dashboard Client
 * 
 * This file powers the interactive frontend of the analysis dashboard.
 * It is responsible for fetching the exported JSON data payload, 
 * rendering the Business Intelligence (BI) charts using Chart.js, 
 * and handling the dynamic drill-down tables when a user clicks 
 * on a specific chart segment.
 */

let fixChart, sourceChart, componentChart, designChart, riskChart, wcagRuleChart, pageChart, toolAgreementChart, problemTypeChart;
let GLOBAL_CLUSTERS = [];
let GLOBAL_ROWS = [];
let GLOBAL_RULE_FIXES = [];

const palette = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f"];

// -------------------------
// 🗺️ ROUTING & STATIC MODE
// -------------------------

function getJobBasePath() {
    const match = window.location.pathname.match(/^\/jobs\/([^/]+)/);
    return match ? `/jobs/${match[1]}` : "";
}

const JOB_BASE_PATH = getJobBasePath();
const STATIC_ANALYSIS_PATH = JOB_BASE_PATH ? `${JOB_BASE_PATH}/data/analysis.json` : "data/analysis.json";
const STATIC_XLSX_PATH = JOB_BASE_PATH ? `${JOB_BASE_PATH}/accessibility_analysis.xlsx` : "accessibility_analysis.xlsx";
let STATIC_MODE = !!JOB_BASE_PATH;

// -------------------------
// 💡 CODE FIX TEMPLATES
// -------------------------

const CODE_FIX_TEMPLATES = {
    // --- Original Rules ---
    "color-contrast": {
        "title": "Increase text contrast ratio to meet WCAG AA (at least 4.5:1)",
        "before": '<p style="color: #999999; background: #ffffff;">Low contrast body text</p>',
        "after": '<p style="color: #595959; background: #ffffff;">Accessible high contrast body text</p>'
    },
    "html-has-lang": {
        "title": "Add a lang attribute to the root html element",
        "before": '<html>',
        "after": '<html lang="en">'
    },
    "page-title": {
        "title": "Include a descriptive title element in the head",
        "before": '<head>\n  <meta charset="UTF-8">\n</head>',
        "after": '<head>\n  <meta charset="UTF-8">\n  <title>Practical Accessibility - Audit Hub</title>\n</head>'
    },
    "landmark-one-main": {
        "title": "Wrap primary content in a <main> landmark",
        "before": '<div id="content">\n  <h1>Dashboard Overview</h1>\n</div>',
        "after": '<main id="content">\n  <h1>Dashboard Overview</h1>\n</main>'
    },
    "skip-link": {
        "title": "Provide a skip link as the first focusable element",
        "before": '<body>\n  <nav id="nav">...</nav>\n  <main>...</main>',
        "after": '<body>\n  <a class="skip-link" href="#main-content">Skip to main content</a>\n  <nav id="nav">...</nav>\n  <main id="main-content">...</main>'
    },
    "focus-visible": {
        "title": "Ensure interactive elements have clear focus styles",
        "before": 'button:focus {\n  outline: none;\n}',
        "after": 'button:focus-visible {\n  outline: 3px solid #2563eb;\n  outline-offset: 2px;\n}'
    },
    "reflow": {
        "title": "Use flexible CSS layouts to prevent horizontal scrolling at 320px",
        "before": '.table-container {\n  width: 800px;\n}',
        "after": '.table-container {\n  width: 100%;\n  overflow-x: auto;\n  max-width: 100vw;\n}'
    },
    "image-alt": {
        "title": "Ensure all img elements have alternative text descriptions",
        "before": '<img src="company-logo.png">',
        "after": '<img src="company-logo.png" alt="Company Logo - Return to Home">'
    },
    "button-name": {
        "title": "Ensure buttons have discernible text for screen reader users",
        "before": '<button><i class="fas fa-search"></i></button>',
        "after": '<button aria-label="Search"><i class="fas fa-search"></i></button>'
    },
    "link-name": {
        "title": "Ensure links have descriptive text instead of generic phrases",
        "before": '<a href="/pricing">Click here</a>',
        "after": '<a href="/pricing">View our transparent pricing plans</a>'
    },
    "label": {
        "title": "Ensure every form input element has an associated label",
        "before": '<input type="email" name="email" placeholder="Enter your email">',
        "after": '<label for="user-email">Email Address</label>\n<input type="email" id="user-email" name="email">'
    },
    "heading-order": {
        "title": "Ensure heading levels increase by one (do not skip levels)",
        "before": '<h1>Main Dashboard</h1>\n<h3>User Statistics</h3>',
        "after": '<h1>Main Dashboard</h1>\n<h2>User Statistics</h2>'
    },
    "aria-hidden-focus": {
        "title": "Ensure aria-hidden elements do not contain focusable elements",
        "before": '<div aria-hidden="true">\n  <button id="close-modal">Close</button>\n</div>',
        "after": '<div aria-hidden="true">\n  <button id="close-modal" tabindex="-1" disabled>Close</button>\n</div>\n<!-- Alternatively, remove aria-hidden if the container needs to be interactive -->\n'
    },
    "target-size": {
        "title": "Ensure touch targets have a minimum size of 24x24 CSS pixels",
        "before": '<button style="padding: 2px;">Close</button>',
        "after": '<button style="min-width: 24px; min-height: 24px; padding: 12px;">Close</button>'
    },
    "region": {
        "title": "Ensure all page content is contained by landmarks or regions",
        "before": '<div>\n  <p>Standalone uncontained text block.</p>\n</div>',
        "after": '<section aria-label="Content section">\n  <p>Standalone text block enclosed within a region.</p>\n</section>'
    },
    "emphasis-semantics": {
        "title": "Use semantic HTML elements for emphasis instead of presentational tags",
        "before": '<p>This is <b>very important</b> information.</p>',
        "after": '<p>This is <strong>very important</strong> information.</p>'
    },
    "heading-hierarchy": {
        "title": "Maintain a proper hierarchical heading structure without gaps",
        "before": '<h1>Main Title</h1>\n<h3>Subsection Title</h3>',
        "after": '<h1>Main Title</h1>\n<h2>Subsection Title</h2>'
    },
    "list-structure": {
        "title": "Ensure list items are properly contained within ul or ol elements",
        "before": '<div>\n  <div>First item</div>\n  <div>Second item</div>\n</div>',
        "after": '<ul>\n  <li>First item</li>\n  <li>Second item</li>\n</ul>'
    },
    "meta-viewport": {
        "title": "Ensure the viewport meta tag does not prevent user scaling and zooming",
        "before": '<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">',
        "after": '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
    },

    // --- Newly Expanded Rules ---
    "frame-title": {
        "title": "Ensure iframe and frame elements have an accessible title attribute",
        "before": '<iframe src="widget.html"></iframe>',
        "after": '<iframe src="widget.html" title="Interactive feedback widget"></iframe>'
    },
    "empty-heading": {
        "title": "Ensure heading elements contain visible, non-empty text",
        "before": '<h2><span></span></h2>',
        "after": '<h2><span>Customer Testimonials</span></h2>'
    },
    "scrollable-region-focusable": {
        "title": "Ensure scrollable regions are accessible via keyboard navigation",
        "before": '<div class="overflow-scroll">\n  <p>Long scrollable content...</p>\n</div>',
        "after": '<div class="overflow-scroll" tabindex="0" role="region" aria-label="Scrollable content">\n  <p>Long scrollable content...</p>\n</div>'
    },
    "aria-allowed-role": {
        "title": "Ensure ARIA roles are valid and allowed for the specific element type",
        "before": '<button role="region">Click Me</button>',
        "after": '<button type="button">Click Me</button>'
    },
    "definition-list": {
        "title": "Ensure definition lists contain only dt and dd child elements",
        "before": '<dl>\n  <div>Header text</div>\n  <dd>Description</dd>\n</dl>',
        "after": '<dl>\n  <dt>Term</dt>\n  <dd>Description</dd>\n</dl>'
    },
    "tabindex": {
        "title": "Avoid positive tabindex values to maintain predictable keyboard tab order",
        "before": '<button tabindex="5">Submit</button>',
        "after": '<button tabindex="0">Submit</button>'
    },
    "autocomplete-valid": {
        "title": "Ensure autocomplete attributes use valid token values for form inputs",
        "before": '<input type="text" name="name" autocomplete="user-fullname">',
        "after": '<input type="text" name="name" autocomplete="name">'
    }
};

// -------------------------
// 🛠️ TOOL METADATA MAPS
// -------------------------

const TOOL_LEVELS = {
    "alfa": "AAA",
    "html-sniffer": "AAA",
    "ibm": "AA",
    "lighthouse": "AA",
    "oobee": "AA",
    "pa11y-axe": "AAA",
    "pa11y-htmlcs": "AAA",
    "uuv": "AAA",
    "axe-core": "AAA",
    "speca11y": "AAA",
    "avalpdf": "AA"
};

const ENGINE_META = {
    "axe-core": { label: "Axe", badge: "🪓", className: "engine-axe" },
    "pa11y-axe": { label: "Axe", badge: "🪓", className: "engine-axe" },
    "html-sniffer": { label: "HTMLCS", badge: "🔍", className: "engine-htmlcs" },
    "htmlcs": { label: "HTMLCS", badge: "🔍", className: "engine-htmlcs" },
    "pa11y-htmlcs": { label: "HTMLCS", badge: "🔍", className: "engine-htmlcs" },
    "html codesniffer": { label: "HTMLCS", badge: "🔍", className: "engine-htmlcs" },
    "ibm": { label: "IBM", badge: "🏢", className: "engine-ibm" },
    "ibm-equal-access": { label: "IBM", badge: "🏢", className: "engine-ibm" },
    "ibm accessibility checker": { label: "IBM", badge: "🏢", className: "engine-ibm" },
    "lighthouse": { label: "Browser", badge: "💡", className: "engine-browser" },
    "a11yhawk": { label: "A11yHawk", badge: "🦅", className: "engine-browser" },
    "uuv": { label: "UUV", badge: "🧪", className: "engine-uuv" },
    "oobee": { label: "Oobee", badge: "🧩", className: "engine-oobee" },
    "speca11y": { label: "Validator", badge: "⚖️", className: "engine-speca11y" },
    "nu-html-checker": { label: "Validator", badge: "⚖️", className: "engine-validator" },
    "alfa": { label: "Alfa", badge: "🧩", className: "engine-alfa" },
    "siteimprove alfa": { label: "Alfa", badge: "🧩", className: "engine-alfa" },
    "contrast-checker": { label: "Visual", badge: "👁️", className: "engine-visual" },
    "dom-tree": { label: "Visual", badge: "👁️", className: "engine-visual" },
    "tab-map": { label: "Keyboard", badge: "⌨️", className: "engine-keyboard" },
    "virtual-screenreader": { label: "AT", badge: "🗣️", className: "engine-at" },
    "avalpdf": { label: "PDF", badge: "📄", className: "engine-pdf" }
};

const DESIGN_SYSTEM_MAPPINGS = {
    interactive: ["button", "btn", "cta", "trigger", "toggle", "menu", "dropdown", "modal", "dialog"],
    forms: ["input", "select", "textarea", "checkbox", "radio", "fieldset", "legend", "form"],
    navigation: ["breadcrumb", "pagination", "tabs", "navbar", "sidebar", "nav"],
    landmarks: ["header", "nav", "main", "footer", "aside", "section", "article"],
    feedback: ["alert", "error", "success", "warning", "hint", "tooltip", "status"]
};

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

function getMatchingRowsForCategory(categoryKey, allRows) {
    const keywords = DESIGN_SYSTEM_MAPPINGS[categoryKey] || [categoryKey];
    return allRows.filter(r => {
        const comp = (r.component || "other").toLowerCase();
        return keywords.some(k => comp.includes(k));
    });
}

// -------------------------
// 🎨 UI HELPERS & FORMATTERS
// -------------------------

function normalizeToolKey(source) {
    return String(source || "").trim().toLowerCase().replace(/_/g, "-");
}

function engineBadgeFor(source) {
    const key = normalizeToolKey(source);
    return ENGINE_META[key] || { label: "Other", badge: "•", className: "engine-other" };
}

function chartToolLabel(tool) {
    const meta = engineBadgeFor(tool);
    return `${meta.badge} ${tool}`;
}

function parseBooleanFlag(val) {
    if (typeof val === "boolean") return val;
    if (typeof val === "string") {
        const lower = val.trim().toLowerCase();
        return ["true", "yes", "1", "y", "t"].includes(lower);
    }
    return Boolean(val);
}

function renderEnginePill(source) {
    const meta = engineBadgeFor(source);
    return `
        <span class="engine-pill ${escapeHtml(meta.className)}" title="Engine family: ${escapeHtml(meta.label)}">
            <span class="engine-icon" aria-hidden="true">${escapeHtml(meta.badge)}</span>
            <span>${escapeHtml(meta.label)}</span>
        </span>
    `;
}

function renderToolNameWithEngine(toolName, sourceKey = toolName) {
    return `
        <span class="tool-label-with-engine">
            <strong>${escapeHtml(toolName)}</strong>
        </span>
    `;
}

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function severityBadgeClass(severity) {
    const key = String(severity || "unknown").toLowerCase();
    if (["critical", "serious", "moderate", "minor"].includes(key)) {
        return `badge-${key}`;
    }
    return "badge-unknown";
}

function priorityBadgeClass(score) {
    const val = Number(score) || 0;
    if (val > 1000) return 'badge-high';
    if (val >= 400) return 'badge-medium';
    return 'badge-low';
}

function getPriorityBadge(score) {
    let label = 'Low';
    let tier = 'low';

    if (score > 5000) {
        label = 'High';
        tier = 'high';
    } else if (score >= 100) {
        label = 'Medium';
        tier = 'medium';
    }

    return `<span class="severityBadge badge-${tier}">${label}</span>`;
}

function resolveSeverity(r) {
    if (!r) return 'moderate';

    // Check explicit numeric rank or severity_sort
    const numericSev = Number(r.severity_sort || r.severity_rank || r.priority);
    if (numericSev === 1) return 'critical';
    if (numericSev === 2) return 'serious';
    if (numericSev === 3) return 'moderate';
    if (numericSev === 4) return 'minor';

    // Extract property across standard, flattened, and speca11y-specific nested paths
    const raw = r.severity || r.impact || r.level || r.severity_level || r.type || r.result
        || r.speca11y_severity || r.speca11ySeverity
        || (r.speca11y && (r.speca11y.severity || r.speca11y.impact || r.speca11y.level))
        || (r.raw && (r.raw.severity || r.raw.impact))
        || (r.finding && (r.finding.severity || r.finding.impact))
        || (r.node && (r.node.impact || r.node.severity || r.node.level))
        || (r.rule && (r.rule.severity || r.rule.impact || r.rule.level))
        || (r.metadata && r.metadata.severity) || "";

    let sev = String(raw).toLowerCase().trim();

    if (['blocker', 'fatal', 'emergency', 'highest'].includes(sev)) return 'critical';
    if (['high', 'severe'].includes(sev)) return 'serious';
    if (['medium', 'normal'].includes(sev)) return 'moderate';
    if (['low', 'trivial'].includes(sev)) return 'minor';

    const validSeverities = ['minor', 'low', 'moderate', 'medium', 'warning', 'serious', 'high', 'critical', 'error'];
    if (validSeverities.includes(sev)) {
        if (sev === 'high') return 'serious';
        if (sev === 'medium') return 'moderate';
        if (sev === 'low') return 'minor';
        return sev;
    }

    // Comprehensive keyword and rule ID matching for edge cases
    const ruleText = String(r.ruleId || r.rule_id || r.code || r.rule_label || r.id || "").toLowerCase();
    const messageText = String(r.message || r.description || r.help || "").toLowerCase();

    if (
        ruleText.includes('critical') || messageText.includes('critical') ||
        ruleText.includes('transparent-content') || ruleText.includes('css-content-visibility') ||
        ruleText.includes('aria-allowed-attr') || ruleText.includes('aria-hidden-content') ||
        ruleText.includes('aria-required') || ruleText.includes('accessibility-support')
    ) {
        return 'critical';
    }

    if (ruleText.includes('color-contrast') || ruleText.includes('img-alt') || ruleText.includes('button-name') || ruleText.includes('serious')) {
        return 'serious';
    }

    if (ruleText.includes('link-name') || ruleText.includes('label') || ruleText.includes('heading')) {
        return 'moderate';
    }

    if (ruleText.includes('region') || ruleText.includes('landmark') || ruleText.includes('minor')) {
        return 'minor';
    }

    return 'moderate';
}
// -------------------------
// 🔗 NAVIGATION UPDATERS
// -------------------------

function updateSitePreviewLink(jobId) {
    const link = document.getElementById("sitePreviewLink");
    if (link) link.href = JOB_BASE_PATH ? `${JOB_BASE_PATH}/site_preview.html` : "site_preview.html";
}

async function updateVirtualScreenreaderLink(jobId) {
    const link = document.getElementById("virtualScreenreaderLink");
    if (!link) return;

    const summaryUrl = JOB_BASE_PATH ? `${JOB_BASE_PATH}/full_job_summary.json` : "full_job_summary.json";

    try {
        const response = await fetchWithRetry(summaryUrl);
        if (!response.ok) {
            link.style.display = "none";
            return;
        }

        const summary = await response.json();
        const tools = summary.tools || {};

        // Check if any of the Visual Explorer tools completed successfully
        const visualTools = ["tab-map", "virtual-screenreader", "contrast-checker", "dom-tree", "colorblind-checker"];
        const hasVisualExplorer = visualTools.some(tool => tools[tool] && tools[tool].status === "ok");

        if (hasVisualExplorer) {
            link.href = JOB_BASE_PATH ? `${JOB_BASE_PATH}/tab_map.html` : "tab_map.html";
            link.style.display = ""; // Ensure it's visible
        } else {
            link.style.display = "none"; // Hide the button if tests weren't run
        }
    } catch (error) {
        // Fallback: hide button if summary cannot be loaded
        link.style.display = "none";
    }
}

function updateTabbingOrderLink(jobId) {
    const link = document.getElementById("tabbingOrderLink");
    if (link) link.href = JOB_BASE_PATH ? `${JOB_BASE_PATH}/tab_map.html` : "tab_map.html";
}

function updateContrastReportLink(jobId) {
    const link = document.getElementById("contrastReportLink");
    if (link) link.href = JOB_BASE_PATH ? `${JOB_BASE_PATH}/contrast_report.html` : "contrast_report.html";
}

function updateColorblindReportLink(jobId) {
    const link = document.getElementById("colorblindReportLink");
    if (link) link.href = JOB_BASE_PATH ? `${JOB_BASE_PATH}/colorblind_report.html` : "colorblind_report.html";
}

// -------------------------
// 🚀 INITIALIZATION & DATA LOADING
// -------------------------

function setStaticMode(enabled) {
    STATIC_MODE = !!enabled;
    const folderInput = document.getElementById("folder");
    const analyzeButton = document.getElementById("analyzeButton");
    const exportButton = document.getElementById("exportButton");
    const modeHint = document.getElementById("modeHint");

    if (folderInput) {
        folderInput.value = enabled ? "Prebuilt job dataset" : folderInput.value;
        folderInput.disabled = enabled;
        folderInput.style.display = enabled ? "none" : "";
    }
    if (analyzeButton) {
        analyzeButton.innerText = enabled ? "Reload Dashboard Data" : "Run Analysis";
        analyzeButton.style.display = enabled ? "none" : "";
    }
    if (exportButton) {
        exportButton.innerText = enabled ? "Download XLSX" : "Export XLSX";
    }
    if (modeHint) {
        modeHint.innerText = enabled
            ? "Static mode: this dashboard is reading prebuilt analysis data and workbook files."
            : "Enter a reports folder and run a live analysis.";
    }
}

async function loadStaticAnalysis() {
    let res;
    try {
        res = await fetchWithRetry(STATIC_ANALYSIS_PATH, { cache: "no-store" });
        if (!res.ok) throw new Error(`Static analysis load failed: ${res.status}`);
    } catch (error) {
        console.warn("Failed to load dashboard data, trying one last time...", error);
        await new Promise(r => setTimeout(r, 1000));
        res = await fetchWithRetry(STATIC_ANALYSIS_PATH, { cache: "no-store" }); // Hail-mary pass
        if (!res.ok) throw new Error(`Static analysis load failed: ${res.status}`);
    }
    
    const data = await res.json();
    applyAnalysisData(data);

    updateSitePreviewLink(data.job_id);
    updateVirtualScreenreaderLink(data.job_id);
    updateTabbingOrderLink(data.job_id);
    updateContrastReportLink(data.job_id);
    updateColorblindReportLink(data.job_id);
}

async function runAnalysis() {
    if (STATIC_MODE) {
        await loadStaticAnalysis();
        return;
    }

    const folder = document.getElementById("folder").value;

    const res = await fetch("/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ folder })
    });

    const data = await res.json();
    applyAnalysisData(data);

    updateSitePreviewLink(data.job_id);
    updateVirtualScreenreaderLink(data.job_id);
    updateTabbingOrderLink(data.job_id);
    updateContrastReportLink(data.job_id);
    updateColorblindReportLink(data.job_id);
}

function applyAnalysisData(data) {
    GLOBAL_CLUSTERS = data.clusters || [];
    GLOBAL_ROWS = data.rows || [];

    updateCards(data);
    renderComponentChart(data.component_heatmap);
    renderWcagSupportPanel();
    renderDesignChart(data.design_heatmap, data.design_heatmap_rows);
    renderWCAGRuleChart(GLOBAL_CLUSTERS);
    renderPageChart(data.issuesperpage);
    renderProblemTypeChart(data.problem_types);
    renderToolAgreementChart(
        data.tool_family_agreement_profile ||
        data.tool_agreement_profile ||
        {}
    );
    renderNextBestFixes(data.next_best_fixes || [], data.next_best_fixes_summary || {});
    renderPageInventoryCheck(data.page_inventory_check || {});
    updateWCAGLevels(data.wcag_levels || {});

    markChartInteractive("problemTypeChart", true, "Click a bar to inspect matching findings");
    markChartInteractive("componentChart", true, "Click a bar to inspect matching findings");
    markChartInteractive("wcagRuleChart", true, "Click a bar to inspect matching findings");
    markChartInteractive("pageChart", true, "Click a bar to inspect matching findings");
    markChartInteractive("toolAgreementChart", false);
    markChartInteractive("designChart", true, "Click a bar to inspect matching findings");
}

// -------------------------
// 📊 CHART FACTORY
// -------------------------

function buildChart(id, labels, values, existing, title = "", onClickHandler = null) {
    const canvas = document.getElementById(id);
    if (!canvas) return;

    const ctx = canvas.getContext("2d");

    if (existing) {
        existing.data.labels = labels;
        existing.data.datasets[0].data = values;
        existing.data.datasets[0].backgroundColor = labels.map((_, i) => palette[i % palette.length]);
        existing.options.plugins.title.text = title;
        existing.options.onClick = (evt, elements) => {
            if (!onClickHandler || !elements.length) return;
            const index = elements[0].index;
            const label = existing.data.labels[index];
            onClickHandler(label);
        };
        existing.update();
        return existing;
    }

    return new Chart(ctx, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                data: values,
                backgroundColor: labels.map((_, i) => palette[i % palette.length])
            }]
        },
        options: {
            responsive: true,
            animation: { duration: 600 },
            plugins: {
                legend: { display: false },
                title: { display: !!title, text: title }
            },
            scales: { y: { beginAtZero: true } },
            onClick: (evt, elements) => {
                if (!onClickHandler || !elements.length) return;
                const index = elements[0].index;
                const label = labels[index];
                onClickHandler(label);
            }
        }
    });
}

function markChartInteractive(id, interactive, hintText = "") {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    canvas.style.cursor = interactive ? "pointer" : "default";
    canvas.title = interactive ? (hintText || "Click to inspect findings") : "";
}

// -------------------------
// 📈 DASHBOARD CARD UPDATERS
// -------------------------

function setInnerTextSafe(id, value) {
    const el = document.getElementById(id);
    if (el) el.innerText = value;
}

function updateCards(data) {
    setInnerTextSafe("violations", data.violations || 0);
    setInnerTextSafe("pages", data.pages || 0);
    setInnerTextSafe("wcag_criteria_affected", data.distinct_wcag_criteria || 0);

    const impactVal = data.shared_pattern_impact !== undefined ? data.shared_pattern_impact : (data.design_system_impact || 0);
    setInnerTextSafe("impact", impactVal + "%");

    setInnerTextSafe("adi", data.accessibility_debt_index || 0);
    setInnerTextSafe("opportunity", (data.accessibility_opportunity_score || 0) + "%");

    setInnerTextSafe("frame_issues", (data.frame_issues || 0) + " frames");
    setInnerTextSafe("frame_pages", (data.frame_pages || 0) + " affected pages");
    setInnerTextSafe("frame_pages_list", data.frame_pages_list || "-");

    setInnerTextSafe("shared_source_rate", (data.shared_source_rate || 0) + "%");
    setInnerTextSafe("top5_page_concentration", (data.top5_page_concentration || 0) + "%");

    const top5 = (data.top5_pages_list && data.top5_pages_list.length) ? data.top5_pages_list.join(", ") : "-";
    setInnerTextSafe("top5_pages_list", top5);

    const conf = data.confidence_counts || {};
    setInnerTextSafe("conf_high", conf.high || 0);
    setInnerTextSafe("conf_medium", conf.medium || 0);
    setInnerTextSafe("conf_low", conf.low || 0);

    const cons = data.consensus_counts || {};
    setInnerTextSafe("cons_verified", cons.verified || 0);
    setInnerTextSafe("cons_likely", cons.likely || 0);
    setInnerTextSafe("cons_single", cons.single || 0);
}

function updateWCAGLevels(levels) {
    document.getElementById("wcag_a").innerText = levels.A ?? 0;
    document.getElementById("wcag_aa").innerText = levels.AA ?? 0;
    document.getElementById("wcag_aaa").innerText = levels.AAA ?? 0;
}

// -------------------------
// 📊 CHART RENDERERS
// -------------------------

function renderWcagSupportPanel() {
    const container = document.getElementById("wcagSupportPanel");
    if (!container) return;

    const rows = [
        ["Axe-core", "A/AA/some AAA", "A/AA/some AAA", "A/AA", "—", "axe-core"],
        ["UUV", "A/AA", "A/AA", "A/AA", "—", "uuv"],
        ["Lighthouse", "A/AA", "A/AA", "A/AA", "—", "lighthouse"],
        ["a11yhawk", "A/AA/AAA", "A/AA/AAA", "A/AA/AAA", "—", "a11yhawk"],
        ["IBM Accessibility Checker", "A/AA", "A/AA", "A/AA", "—", "ibm"],
        ["Oobee", "A/AA/some AAA", "A/AA/some AAA", "Limited", "—", "oobee"],
        ["Pa11y Axe", "A/AA/AAA", "A/AA/AAA", "A/AA", "—", "pa11y-axe"],
        ["Pa11y HTMLCS", "A/AA/AAA", "A/AA/AAA", "A/AA", "—", "pa11y-htmlcs"],
        ["HTML CodeSniffer", "A/AA/AAA", "A/AA/AAA", "No", "—", "html-sniffer"],
        ["Siteimprove Alfa", "A/AA/AAA*", "A/AA/AAA*", "No", "—", "alfa"],
        ["SpecA11y", "A/AA/AAA", "A/AA/AAA", "A/AA/AAA", "🧪 Draft outcomes", "speca11y"],
        ["Nu HTML Checker", "Markup / ARIA", "Markup / ARIA", "Markup / ARIA", "—", "nu-html-checker"],
    ];

    container.innerHTML = `
        <div class="fix-table-wrap">
            <table class="fix-table">
                <thead>
                    <tr>
                        <th>Tool Framework</th>
                        <th>WCAG 2.0</th>
                        <th>WCAG 2.1</th>
                        <th>WCAG 2.2</th>
                        <th>WCAG 3 Draft</th>
                    </tr>
                </thead>
                <tbody>
                    ${rows.map(row => `
                        <tr>
                            <td>${renderToolNameWithEngine(row[0], row[5])}</td>
                            <td>${escapeHtml(row[1])}</td>
                            <td>${escapeHtml(row[2])}</td>
                            <td>${escapeHtml(row[3])}</td>
                            <td>${escapeHtml(row[4])}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>
    `;
}

function renderComponentChart(data) {
    const rawLabels = Object.keys(data || {});
    const displayLabels = rawLabels.map(label =>
        String(label || "").replace(/_/g, " ").replace(/\b\w/g, ch => ch.toUpperCase())
    );
    const values = Object.values(data || {});

    componentChart = buildChart(
        "componentChart",
        displayLabels,
        values,
        componentChart,
        "Component Heatmap",
        (label) => {
            const index = displayLabels.indexOf(label);
            const rawLabel = index >= 0 ? rawLabels[index] : label;
            const matches = GLOBAL_ROWS.filter(r => (r.component || "other") === rawLabel);
            showDrilldown("Component: " + label, matches);
        }
    );
}

function renderDesignChart(data, heatmapRows) {
    const rawLabels = Object.keys(data || {});
    const displayLabels = rawLabels.map(label =>
        String(label || "").replace(/_/g, " ").replace(/\b\w/g, ch => ch.toUpperCase())
    );
    const values = Object.values(data || {});

    // Gracefully handle empty states if no data is found
    if (rawLabels.length === 0) {
        return;
    }

    designChart = buildChart(
        "designChart",
        displayLabels,
        values,
        designChart,
        "Design Category Heatmap",
        (label) => {
            const index = displayLabels.indexOf(label);
            const rawLabel = index >= 0 ? rawLabels[index] : label;

            // Filter global rows by the row's actual category property
            const matches = GLOBAL_ROWS.filter(r => (r.design_category || "other") === rawLabel);

            showDrilldown("Design Category: " + label, matches);
        }
    );
}

function renderProblemTypeChart(data) {
    const labels = Object.keys(data || {});
    const values = Object.values(data || {});

    problemTypeChart = buildChart(
        "problemTypeChart",
        labels,
        values,
        problemTypeChart,
        "Top Problem Types",
        (label) => {
            const map = {
                "Forms": ["form", "form_field", "file_upload"],
                "Interactive": ["button", "modal", "dialog", "accordion"],
                "Navigation": ["navigation", "tabs", "breadcrumb", "link"],
                "Content": ["heading", "text", "list", "card"],
                "Media": ["image", "icon"],
                "Structure": ["layout", "table", "frame"]
            };

            const matches = GLOBAL_ROWS.filter(r => {
                const comp = (r.component || "other").toLowerCase();

                if (label === "Other") {
                    // Gather all components explicitly mapped above
                    const allMappedComponents = new Set(Object.values(map).flat());
                    // Catch anything not in the map, or explicitly labeled "other"
                    return !allMappedComponents.has(comp) || comp === "other";
                }

                return (map[label] || []).includes(comp);
            });

            showDrilldown("Problem Type: " + label, matches);
        }
    );
}

function renderToolAgreementChart(data) {
    const profile = data || {};
    const entries = Object.entries(profile);

    const labels = entries.map(([key]) => key);
    const displayLabels = labels.map(chartToolLabel);

    // Pull the raw counts so bars have varying lengths
    const crossFamily = entries.map(([, stats]) => stats.multi_family || 0);
    const sameFamily = entries.map(([, stats]) => stats.same_family_only || 0);
    const unique = entries.map(([, stats]) => stats.unique || 0);

    // Calculate the total raw count for each tool row
    const rowTotals = entries.map(([, stats]) => {
        const m = stats.multi_family || 0;
        const s = stats.same_family_only || 0;
        const u = stats.unique || 0;
        return m + s + u;
    });

    // Find the max bar length across all tools and add 10% breathing room
    const maxTotal = Math.max(...rowTotals, 5);
    const dynamicMax = Math.ceil(maxTotal * 1.1);

    const canvas = document.getElementById("toolAgreementChart");
    if (!canvas) return;

    const ctx = canvas.getContext("2d");

    const chartData = {
        labels: displayLabels,
        datasets: [
            { label: "Cross-family agreement", data: crossFamily, backgroundColor: palette[0] },
            { label: "Same-family only", data: sameFamily, backgroundColor: palette[1] },
            { label: "Unique", data: unique, backgroundColor: palette[2] }
        ]
    };

    const chartOptions = {
        responsive: true,
        indexAxis: "y",
        plugins: {
            title: { display: true, text: "Tool Family Agreement Profile" },
            tooltip: {
                callbacks: {
                    title: (items) => {
                        const index = items?.[0]?.dataIndex ?? 0;
                        return labels[index] || items?.[0]?.label || "";
                    }
                }
            }
        },
        scales: {
            x: {
                stacked: true,
                beginAtZero: true,
                max: dynamicMax, // Restricts the X-axis right past the longest bar!
                title: { display: true, text: "Proportion of findings (%)" }
            },
            y: { stacked: true }
        }
    };

    if (toolAgreementChart) {
        toolAgreementChart.data = chartData;
        toolAgreementChart.options = chartOptions;
        toolAgreementChart.update();
        return;
    }

    toolAgreementChart = new Chart(ctx, { type: "bar", data: chartData, options: chartOptions });
}

function renderPageChart(data) {
    const entries = Object.entries(data || {}).sort((a, b) => b[1] - a[1]);
    const labels = entries.map(([label]) => label);
    const values = entries.map(([, count]) => count);

    pageChart = buildChart(
        "pageChart",
        labels,
        values,
        pageChart,
        "Issues per page",
        (label) => {
            const target = String(label || "").trim();
            const targetLower = target.toLowerCase();
            const targetBase = targetLower.split("/").pop();

            const matches = GLOBAL_ROWS.filter(r => {
                const pageFiles = Array.isArray(r.files) && r.files.length > 0 ? r.files : [r.page];
                return pageFiles.some(f => {
                    if (!f) return false;
                    const fStr = String(f).trim();
                    const fLower = fStr.toLowerCase();
                    const fBase = fLower.split("/").pop();
                    return fLower === targetLower || fBase === targetBase || fStr === target;
                });
            });

            showDrilldown(`Page: ${label}`, matches);
        }
    );
}

function isValidWcagCode(value) {
    if (value === null || value === undefined) return false;
    return /^\d+\.\d+\.\d+$/.test(String(value).trim());
}

function normalizeWcagCode(value) {
    if (!value && value !== 0) return null;
    const raw = String(value).trim();
    if (isValidWcagCode(raw)) return raw;
    const match = raw.match(/\b\d+\.\d+\.\d+\b/);
    return match ? match[0] : null;
}

function renderWCAGRuleChart(clusters) {
    const counts = {};

    clusters.forEach(c => {
        const wcag = normalizeWcagCode(c.wcag);
        if (!wcag) return;
        counts[wcag] = (counts[wcag] || 0) + (c.count || 0);
    });

    const labels = Object.keys(counts);
    const values = Object.values(counts);

    wcagRuleChart = buildChart(
        "wcagRuleChart",
        labels,
        values,
        wcagRuleChart,
        "WCAG Rule Breakdown",
        (label) => {
            const targetLabel = String(label).trim();
            const matches = GLOBAL_ROWS.filter(r => {
                const rowCode = normalizeWcagCode(r.wcag || r.ruleId);
                return rowCode === label;
            });
            showDrilldown("WCAG: " + targetLabel, matches);
        }
    );
}

// -------------------------
// 🔎 DRILL-DOWN TABLES
// -------------------------

let DRILLDOWN_ITEMS = [];
let DRILLDOWN_FILTERED_ITEMS = [];
let DRILLDOWN_TITLE = "";
let DRILLDOWN_PAGE = 1;
let DRILLDOWN_PAGE_SIZE = 25;
let searchTimeout;

function showDrilldown(title, items) {
    DRILLDOWN_TITLE = title || "Details";
    DRILLDOWN_ITEMS = Array.isArray(items) ? items : [];
    DRILLDOWN_PAGE = 1;

    const searchInput = document.getElementById("drilldown-search");
    const pageSizeSelect = document.getElementById("drilldown-page-size");

    if (searchInput) searchInput.value = "";
    if (pageSizeSelect && pageSizeSelect.value) {
        DRILLDOWN_PAGE_SIZE = parseInt(pageSizeSelect.value, 10) || 25;
    }

    applyDrilldownFilters();
}

function getDrilldownSearchValue() {
    const input = document.getElementById("drilldown-search");
    return input ? String(input.value || "").trim().toLowerCase() : "";
}

function debounceSearch() {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(applyDrilldownFilters, 250);
}

function applyDrilldownFilters() {
    const query = getDrilldownSearchValue();

    if (!query) {
        DRILLDOWN_FILTERED_ITEMS = [...DRILLDOWN_ITEMS];
    } else {
        DRILLDOWN_FILTERED_ITEMS = DRILLDOWN_ITEMS.filter(i => {
            const haystack = [
                i.rule_label, i.rule_name, i.ruleId, i.rule_id,
                i.wcag_title, i.wcag, i.component_display, i.component,
                i.issue_scope, i.display_pattern, i.pattern,
                i.page_display, i.page, i.page_name, i.source,
                Array.isArray(i.sources) ? i.sources.join(" ") : i.sources,
                i.message, i.description, i.dom_path, i.selector,
                i.xpath, i.path, i.dom, i.fingerprint, i.severity
            ].filter(Boolean).join(" ").toLowerCase();

            return haystack.includes(query);
        });
    }

    DRILLDOWN_PAGE = 1;
    renderDrilldownPage();
}

function updateDrilldownPageSize(value) {
    DRILLDOWN_PAGE_SIZE = parseInt(value, 10) || 25;
    DRILLDOWN_PAGE = 1;
    renderDrilldownPage();
}

function changeDrilldownPage(delta) {
    const totalPages = Math.max(1, Math.ceil(DRILLDOWN_FILTERED_ITEMS.length / DRILLDOWN_PAGE_SIZE));
    DRILLDOWN_PAGE = Math.min(totalPages, Math.max(1, DRILLDOWN_PAGE + delta));
    renderDrilldownPage();
}

function renderDrilldownPage() {
    const container = document.getElementById("drilldown");
    const content = document.getElementById("drilldown-content");
    const titleEl = document.getElementById("drilldown-title");

    if (!container || !content || !titleEl) return;

    titleEl.innerText = DRILLDOWN_TITLE;

    const totalItems = DRILLDOWN_FILTERED_ITEMS.length;
    const totalPages = Math.max(1, Math.ceil(totalItems / DRILLDOWN_PAGE_SIZE));
    const start = totalItems === 0 ? 0 : (DRILLDOWN_PAGE - 1) * DRILLDOWN_PAGE_SIZE;
    const end = start + DRILLDOWN_PAGE_SIZE;
    const pageItems = DRILLDOWN_FILTERED_ITEMS.slice(start, end);

    let html = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:10px 0 14px 0;border-bottom:1px solid #eee;">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                <label for="drilldown-search"><strong>Search</strong></label>
                <input
                    id="drilldown-search"
                    type="text"
                    placeholder="Filter current results"
                    value="${escapeHtml(getDrilldownSearchValue())}"
                    oninput="debounceSearch()"
                    style="padding:8px 10px;min-width:260px;border:1px solid #d0d7de;border-radius:8px;"
                >
            </div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                <label for="drilldown-page-size"><strong>Page size</strong></label>
                <select
                    id="drilldown-page-size"
                    onchange="updateDrilldownPageSize(this.value)"
                    style="padding:8px 10px;border:1px solid #d0d7de;border-radius:8px;"
                >
                    <option value="10" ${DRILLDOWN_PAGE_SIZE === 10 ? "selected" : ""}>10</option>
                    <option value="25" ${DRILLDOWN_PAGE_SIZE === 25 ? "selected" : ""}>25</option>
                    <option value="50" ${DRILLDOWN_PAGE_SIZE === 50 ? "selected" : ""}>50</option>
                    <option value="100" ${DRILLDOWN_PAGE_SIZE === 100 ? "selected" : ""}>100</option>
                </select>
            </div>
        </div>
    `;

    pageItems.forEach(i => {
        const ruleLabel = escapeHtml(i.rule_label || i.ruleId || "Unknown");
        const componentLabel = escapeHtml(i.component || "Other");
        const sourceRaw = i.source || "-";
        const pageLabel = escapeHtml(
            i.page_display ||
            (i.page !== "Unknown" ? i.page : null) ||
            (Array.isArray(i.files) && i.files.length > 0 ? i.files[0] : "Unknown page")
        );

        const patternLabel = escapeHtml(i.display_pattern || i.pattern || "");
        const rawHtmlLabel = i.dom ? escapeHtml(i.dom) : "";
        const sourceLabel = escapeHtml(sourceRaw);

        const sourceHtml = sourceRaw && sourceRaw !== "-"
            ? `${renderEnginePill(sourceRaw)} ${sourceLabel}`
            : sourceLabel;

        const messageLabel = escapeHtml(i.message || i.description || "");
        const fingerprintLabel = escapeHtml(i.fingerprint || "");
        const frameWarning = i.component === "frame"
            ? "<br><span style='color:#e15759'>⚠️ Frame-based layout</span>"
            : "";

        const findingSev = resolveSeverity(i);

        // 1. Look up suggested fix or fallback to AI button
        const ruleIdKey = i.ruleId || i.rule_id || "";
        const suggestedFix = CODE_FIX_TEMPLATES[ruleIdKey];

        let fixHtml = "";
        const uniqueContainerId = `ai-fix-container-${Math.random().toString(36).substring(2, 9)}`;

        if (suggestedFix) {
            fixHtml = `
                <div style="margin-top: 10px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px;">
                    <strong style="font-size: 0.8125rem; color: #047857; display: block; margin-bottom: 6px;">
                        Suggested Fix: ${escapeHtml(suggestedFix.title)}
                    </strong>
                    <div style="font-family: monospace; font-size: 0.75rem; display: grid; gap: 6px;">
                        <div style="background: #fef2f2; padding: 6px; border-radius: 4px;"><strong>Before:</strong> <code>${escapeHtml(suggestedFix.before)}</code></div>
                        <br>
                        <div style="background: #f0fdf4; padding: 6px; border-radius: 4px;"><strong>After:</strong> <code>${escapeHtml(suggestedFix.after)}</code></div>
                    </div>
                </div>
            `;
        } else { }
        // else {
        //     const safeRuleId = escapeHtml(ruleIdKey);
        //     const safeMessage = escapeHtml(i.message || i.description || "");
        //     const safeDom = escapeHtml(i.dom || i.selector || "");

        //     fixHtml = `
        //         <div style="margin-top: 10px;" id="${uniqueContainerId}">
        //             <button 
        //                 onclick="requestAiRemediation('${safeRuleId}', '${safeMessage}', '${safeDom}', '${uniqueContainerId}')"
        //                 style="background: #047857; color: white; border: none; padding: 6px 12px; font-size: 0.75rem; border-radius: 4px; cursor: pointer;">
        //                 Ask Gemini for Code Fix
        //             </button>
        //         </div>
        //     `;
        // }


        // 2. Single consolidated card append
        html += `
            <div style="padding:10px;border-bottom:1px solid #eee;">
                <b>${ruleLabel}</b> <span class="badge ${severityBadgeClass(findingSev)}">${escapeHtml(findingSev.charAt(0).toUpperCase() + findingSev.slice(1))}</span><br>
                <strong>Page:</strong> ${pageLabel}<br>
                <strong>Component:</strong> ${componentLabel}<br>
                ${patternLabel ? `<strong>Pattern:</strong> <span style="font-family:monospace; font-size:12px;">${patternLabel}</span><br>` : ""}
                <strong>Source:</strong> ${sourceHtml}<br>
                ${fingerprintLabel ? `<strong>Fingerprint:</strong> <span style="font-family:monospace; font-size:12px;">${fingerprintLabel}</span>` : ""}
                ${frameWarning}
                ${messageLabel ? `<div style="margin-top:6px;color:#666;font-size:12px; white-space: pre-wrap;">${messageLabel}</div>` : ""}
                
                ${rawHtmlLabel ? `
                <div style="margin-top:8px;">
                    <strong>Failing HTML:</strong>
                    <pre style="background:#f1f5f9; padding:8px; border-radius:6px; font-size:11px; overflow-x:auto;"><code>${rawHtmlLabel}</code></pre>
                </div>` : ""}

                ${fixHtml}
            </div>
        `;
    });

    const showingFrom = totalItems === 0 ? 0 : start + 1;
    const showingTo = Math.min(end, totalItems);

    html += `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:12px 0 0 0;gap:12px;flex-wrap:wrap;">
            <button onclick="changeDrilldownPage(-1)" ${DRILLDOWN_PAGE <= 1 ? "disabled" : ""}>Previous</button>
            <div>
                Showing ${showingFrom}-${showingTo} of ${totalItems}
                (Page ${Math.min(DRILLDOWN_PAGE, totalPages)} of ${totalPages})
            </div>
            <button onclick="changeDrilldownPage(1)" ${DRILLDOWN_PAGE >= totalPages ? "disabled" : ""}>Next</button>
        </div>
    `;

    content.innerHTML = html || "<p>No data</p>";
    container.style.display = "block";
}

async function requestAiRemediation(ruleId, message, domSnippet, containerId) {
    const container = document.getElementById(containerId);
    container.innerHTML = `<p class="muted-text">🤖 Gemini is analyzing component structure...</p>`;

    try {
        const response = await fetch('/api/generate-ai-fix', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                rule_id: ruleId,
                message: message,
                dom_snippet: domSnippet
            })
        });

        if (!response.ok) throw new Error("AI service unavailable");
        const fix = await response.json();

        container.innerHTML = `
            <div style="margin-top: 8px; background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 6px; padding: 10px;">
                <strong style="color: #166534; font-size: 0.8125rem; display: block; margin-bottom: 4px;">
                    ✨ AI Remediation Guidance:
                </strong>
                <p style="font-size: 0.75rem; color: #374151; margin-bottom: 8px;">${escapeHtml(fix.explanation)}</p>
                <div style="font-family: monospace; font-size: 0.75rem; display: grid; gap: 6px;">
                    <div style="background: #fef2f2; padding: 6px; border-radius: 4px;"><strong>Before:</strong> <code>${escapeHtml(fix.before_code)}</code></div>
                    <div style="background: #f0fdf4; padding: 6px; border-radius: 4px;"><strong>After:</strong> <code>${escapeHtml(fix.after_code)}</code></div>
                </div>
            </div>
        `;
    } catch (err) {
        container.innerHTML = `<p style="color: #e15759; font-size: 0.75rem;">Failed to load AI fix.</p>`;
    }
}

function renderNextBestFixes(items, summary) {
    const sourceRows = GLOBAL_ROWS.length > 0 ? GLOBAL_ROWS : items;

    if (summary) {
        window.GLOBAL_SUMMARY = summary;
    } else {
        summary = window.GLOBAL_SUMMARY || {};
    }

    const groupByEl = document.getElementById("fixGroupBy");
    const groupBy = groupByEl ? groupByEl.value : "rule";

    const groupMap = {};
    const sevWeight = {
        minor: 1, low: 1, moderate: 2, medium: 2, warning: 2,
        serious: 3, high: 4, critical: 5, error: 5, violation: 5
    };

    function inferOwnerTeam(r) {
        const rule = String(r.ruleId || r.rule_id || "").toLowerCase();
        const comp = String(r.component || "").toLowerCase();

        if (rule.includes('contrast') || rule.includes('color')) return "Design System";
        if (comp === 'button' || comp === 'modal' || comp === 'navigation' || comp === 'form') return "Frontend Platform";
        if (rule.includes('heading') || rule.includes('region') || rule.includes('landmark') || rule.includes('alt')) return "Content & IA";
        if (rule.includes('focus') || rule.includes('keyboard') || comp === 'layout') return "Accessibility Core";

        return "Frontend Platform";
    }

    sourceRows.forEach((r) => {
        let groupKey, displayLabel;
        const pageName = r.page || (Array.isArray(r.files) ? r.files[0] : "Unknown page");
        const rowSeverity = resolveSeverity(r);
        const rowOwner = r.owner_team || r.ownerTeam || r.assigned_team || r.team || r.owner || inferOwnerTeam(r);

        if (groupBy === "component") {
            groupKey = r.component || r.category || "Other";
            displayLabel = groupKey;
        } else if (groupBy === "ranking" || groupBy === "priority") {
            const weight = sevWeight[rowSeverity] || 2;
            let rankGroup = 'Low';
            if (weight >= 4) rankGroup = 'High';
            else if (weight >= 2) rankGroup = 'Medium';
            groupKey = rankGroup;
            displayLabel = rankGroup;
        } else if (groupBy === "severity") {
            groupKey = rowSeverity;
            displayLabel = rowSeverity.charAt(0).toUpperCase() + rowSeverity.slice(1);
        } else if (groupBy === "source") {
            groupKey = r.source || r.tool || "Unknown Source";
            displayLabel = groupKey;
        } else if (groupBy === "page") {
            groupKey = r.page || "Unknown Page";
            displayLabel = groupKey;
        } else if (groupBy === "pattern") {
            groupKey = r.selector || r.path || r.xpath || r.pattern || r.display_pattern || "-";
            displayLabel = groupKey;
        } else if (groupBy === "wcag") {
            groupKey = r.wcag || "-";
            displayLabel = groupKey;
        } else if (groupBy === "owner") {
            groupKey = rowOwner;
            displayLabel = rowOwner;
        } else {
            groupKey = r.rule_label || r.ruleId || r.rule_id || r.code || "Unknown Rule";
            displayLabel = groupKey;
        }

        if (!groupMap[groupKey]) {
            groupMap[groupKey] = {
                group_key: groupKey,
                rule_label: displayLabel,
                severity: rowSeverity,
                component: r.component || "Other",
                findings: [],
                pages: new Set()
            };
        } else {
            const currentWeight = sevWeight[groupMap[groupKey].severity] || 0;
            const newWeight = sevWeight[rowSeverity] || 0;
            if (newWeight > currentWeight) {
                groupMap[groupKey].severity = rowSeverity;
            }
        }

        groupMap[groupKey].findings.push(r);
        if (pageName && pageName !== "Unknown page") {
            groupMap[groupKey].pages.add(pageName);
        }
    });

    const aggregatedFixes = Object.values(groupMap).map((group, index) => {
        const findingsCount = group.findings.length;
        const affectedPagesCount = group.pages.size;

        const severityMultiplier = sevWeight[group.severity] || 2;
        const priorityScore = findingsCount * Math.max(1, affectedPagesCount) * severityMultiplier;

        let groupOwner = groupBy === "owner" ? group.group_key : "-";
        if (groupOwner === "-") {
            for (const f of group.findings) {
                const potentialOwner = f.owner_team || f.ownerTeam || f.assigned_team || f.team || f.owner;
                if (potentialOwner) {
                    groupOwner = potentialOwner;
                    break;
                }
            }
            if (groupOwner === "-") {
                groupOwner = inferOwnerTeam(group.findings[0]);
            }
        }

        return {
            top_fix_rank: index + 1,
            group_key: group.group_key,
            rule_label: group.rule_label,
            component_display: group.component,
            severity: group.severity,
            severity_display: group.severity.charAt(0).toUpperCase() + group.severity.slice(1),
            findings_count: findingsCount,
            affected_pages_count: affectedPagesCount,
            pages: Array.from(group.pages),
            priority_score: priorityScore, // <-- Keep this as the raw number
            findings: group.findings,
            owner: groupOwner
        };
    });

    aggregatedFixes.sort((a, b) => b.priority_score - a.priority_score);
    aggregatedFixes.forEach((item, idx) => item.top_fix_rank = idx + 1);

    window.GLOBAL_RULE_FIXES = aggregatedFixes;

    const container = document.getElementById("nextBestFixes");
    if (!container) return;

    if (!aggregatedFixes.length) {
        container.innerHTML = "<p>No prioritized fixes yet.</p>";
        return;
    }

    const systemicTotal = aggregatedFixes.filter(i => i.affected_pages_count > 1).length;
    const systemicFixesEl = document.getElementById("systemicFixes");
    if (systemicFixesEl) systemicFixesEl.innerText = systemicTotal;

    const top5PagesEl = document.getElementById("top5Pages");
    if (top5PagesEl) top5PagesEl.innerText = summary?.pages_impacted_top5 ?? summary?.top_pages_count ?? 5;

    const topOwnerTeamEl = document.getElementById("topOwnerTeam");
    if (topOwnerTeamEl) topOwnerTeamEl.innerText = summary?.top_owner_team || summary?.owner_team || "Frontend Platform";

    const maxPriority = Math.max(...aggregatedFixes.map(i => i.priority_score || 0), 1);
    const top10Fixes = aggregatedFixes.slice(0, 10);

    const rowsHtml = top10Fixes.map((item) => {
        const priorityPct = Math.max(8, Math.round(((item.priority_score || 0) / maxPriority) * 100));
        const pagesLabel = item.affected_pages_count === 1 ? "page" : "pages";
        const findingsLabel = item.findings_count === 1 ? "finding" : "findings";

        const isSystemic = item.affected_pages_count > 1;
        const systemicBadge = isSystemic
            ? '<span class="badge badge-systemic">Yes</span>'
            : '<span class="badge badge-muted">No</span>';

        // When grouping by owner, change the second column header/label context slightly if desired
        // const issueGroupTitle = groupBy === "owner" ? `Team Cluster (${item.findings_count} issues)` : (item.rule_label || "Unknown");
        const issueGroupTitle = groupBy === "owner" ? (item.owner || "Unassigned") : (item.rule_label || "Unknown");
        const issueGroupSubtitle = groupBy === "owner" ? `Team workload (${item.findings_count}${findingsLabel})` : "Batch remediation candidate";

        return `
            <tr onclick="showNextBestFixDrilldown('${encodeURIComponent(item.group_key || '')}')">
                <td><span class="rank-pill">#${item.top_fix_rank || ''}</span></td>
                <td>
                    <div><strong>${escapeHtml(issueGroupTitle)}</strong></div>
                    <div class="muted-text">${issueGroupSubtitle}</div>
                </td>
                <td>${getPriorityBadge(item.priority_score)}</td>
                <td>${item.findings_count || 0} <span class="muted-text">${findingsLabel}</span></td>
                <td>${item.affected_pages_count || 0} <span class="muted-text">${pagesLabel}</span></td>
                <td>${systemicBadge}</td>
                <td>${escapeHtml(item.owner || "-")}</td>
                <td class="priority-cell">
                    <strong>${item.priority_score || 0}</strong>
                    <div class="priority-bar"><div class="priority-fill" style="width:${priorityPct}%"></div></div>
                </td>
            </tr>
        `;
    }).join("");

    container.innerHTML = `
        <div class="fix-table-wrap">
            <table class="fix-table">
                <thead>
                    <tr>
                        <th>Rank</th>
                        <th>${groupBy === "owner" ? "Team / Owner" : "Issue Group"}</th>
                        <th>Ranking</th>
                        <th>Findings</th>
                        <th>Pages Impacted</th>
                        <th>Systemic</th>
                        <th>Owner</th>
                        <th>Priority</th>
                    </tr>
                </thead>
                <tbody>${rowsHtml}</tbody>
            </table>
        </div>
    `;
}

function showNextBestFixDrilldown(encodedKey) {
    const key = decodeURIComponent(encodedKey || "");
    const fixItem = (window.GLOBAL_RULE_FIXES || []).find(i =>
        i.group_key === key || i.rule_label === key
    );

    if (!fixItem) return;

    const affectedPages = fixItem.pages || [];
    const pagesString = affectedPages.length > 0 ? affectedPages.join(", ") : "Unknown page";
    const matchingRows = fixItem.findings || [];

    let displayRows = [];

    if (matchingRows.length > 0) {
        displayRows = matchingRows.map(r => {
            const toolKey = normalizeToolKey(r.source);
            const resolvedPattern = (toolKey === "speca11y" || toolKey === "nu-html-checker" || toolKey === "validator")
                ? (r.selector || r.path || r.xpath || r.pattern || r.display_pattern || "-")
                : (r.display_pattern || r.pattern || r.selector || "-");

            const htmlVal = r.dom || r.html || r.snippet || r.element || "";

            return {
                ...r,
                page_display: pagesString,
                severity: resolveSeverity(r),
                component: r.component || fixItem.component_display || "-",
                pattern: resolvedPattern,
                display_pattern: resolvedPattern,
                source: r.source || "🧪",
                fingerprint: r.fingerprint || "-",
                message: r.message || r.description || "",
                dom: htmlVal
            };
        });
    } else {
        displayRows = [{
            page_display: pagesString,
            severity: "-",
            component: fixItem.component_display || "-",
            pattern: "-",
            display_pattern: "-",
            source: "🧪",
            fingerprint: "-",
            message: "Remediation candidate",
            dom: ""
        }];
    }

    showDrilldown(`Fix Candidate: ${fixItem.rule_label}`, displayRows);
}
// -------------------------
// 🩺 INVENTORY & DIAGNOSTICS
// -------------------------

function renderInventoryStatusBadge(status) {
    const raw = String(status || "").trim();
    const lower = raw.toLowerCase();

    let label = raw || "Unknown";
    let cls = "badge-local";

    if (
        lower === "partial" ||
        lower === "warning" ||
        lower.includes("review") ||
        lower.includes("mismatch") ||
        lower.includes("missing") ||
        lower.includes("extra")
    ) {
        label = "Needs review";
        cls = "badge-serious";
    } else if (lower === "complete" || lower === "ok") {
        label = "Complete";
        cls = "badge-systemic";
    }

    return `<span class="badge ${cls}">${escapeHtml(label)}</span>`;
}

function renderPageInventoryCheck(inventory) {
    const container = document.getElementById("pageInventoryCheck");
    if (!container) return;

    const rawRows = inventory?.rows ?? inventory?.pages ?? inventory?.items ?? inventory?.page_rows ?? inventory?.details ?? [];
    let allRows = Array.isArray(rawRows) ? JSON.parse(JSON.stringify(rawRows)) : [];

    const rawTools = inventory?.tool_folders ?? inventory?.toolFolders ?? inventory?.tools ?? [];
    let toolList = Array.isArray(rawTools) ? rawTools : String(rawTools || "").split(",").map(s => s.trim()).filter(Boolean);

    const IGNORED_TOOLS = ["colorblind-checker"];
    toolList = toolList.filter(t => !IGNORED_TOOLS.includes(t));

    allRows = allRows.map(row => {
        let p = row.present_in ?? row.presentIn ?? row.tools_present ?? [];
        let m = row.missing_from ?? row.missingFrom ?? row.tools_missing ?? [];

        let presentList = (Array.isArray(p) ? p : String(p || "").split(",")).map(s => s.trim()).filter(t => t && !IGNORED_TOOLS.includes(t));
        let missingList = (Array.isArray(m) ? m : String(m || "").split(",")).map(s => s.trim()).filter(t => t && !IGNORED_TOOLS.includes(t));

        let newStatus = String(row.status || "").trim().toLowerCase();

        if (missingList.length === 0 && presentList.length > 0) {
            newStatus = "complete";
        }

        return {
            ...row,
            status: newStatus,
            present_in: presentList,
            missing_from: missingList,
            coverage: `${presentList.length}/${toolList.length}`
        };
    });

    const toolFolderCount = toolList.length || "—";

    const reviewRows = allRows.filter(row => {
        const status = String(row.status || "").trim().toLowerCase();
        return !["complete", "ok"].includes(status);
    });

    const completeRows = allRows.filter(row => {
        const status = String(row.status || "").trim().toLowerCase();
        return ["complete", "ok"].includes(status);
    });

    const computedMismatchPages = reviewRows.length;
    const computedCompletePages = completeRows.length;
    const computedMissingReports = reviewRows.reduce((sum, row) => sum + (row.missing_from ? row.missing_from.length : 0), 0);

    const completePages = computedCompletePages || "—";
    const mismatchPages = computedMismatchPages || "—";
    const missingReports = computedMissingReports || "—";

    let friendlyStatus = "—";
    if (reviewRows.length > 0) {
        friendlyStatus = "Needs review";
    } else if (allRows.length > 0) {
        friendlyStatus = "Complete";
    }

    document.getElementById("inventoryStatus").textContent = friendlyStatus;
    document.getElementById("inventoryTools").textContent = toolFolderCount;
    document.getElementById("inventoryCompletePages").textContent = completePages;
    document.getElementById("inventoryMismatchPages").textContent = mismatchPages;
    document.getElementById("inventoryMissingReports").textContent = missingReports;

    if (!allRows.length) {
        container.innerHTML = `<div class="inventory-summary-note inventory-warn">Inventory data unavailable.</div>`;
        return;
    }

    if (!reviewRows.length) {
        container.innerHTML = `<div class="inventory-summary-note inventory-ok">No pages need review. Cross-tool inventory looks complete.</div>`;
        return;
    }

    const summaryNote = `${reviewRows.length} page${reviewRows.length === 1 ? "" : "s"} need review.`;

    const tableRows = reviewRows.map(row => {
        const presentList = row.present_in;
        const missingList = row.missing_from;
        const coverage = row.coverage;

        return `
            <tr>
                <td>${escapeHtml(row.page || row.page_key || row.pageKey || "")}</td>
                <td>${renderInventoryStatusBadge(row.status)}</td>
                <td>${escapeHtml(String(coverage))}</td>
                <td>${escapeHtml(presentList.join(", "))}</td>
                <td>${escapeHtml(missingList.length ? missingList.join(", ") : "None")}</td>
            </tr>
        `;
    }).join("");

    container.innerHTML = `
        <div class="inventory-summary-note inventory-warn">
            ${escapeHtml(summaryNote)}
        </div>
        <div class="fix-table-wrap">
            <table class="fix-table">
                <thead>
                    <tr>
                        <th>Page</th>
                        <th>Status</th>
                        <th>Coverage</th>
                        <th>Present In</th>
                        <th>Missing From</th>
                    </tr>
                </thead>
                <tbody>
                    ${tableRows}
                </tbody>
            </table>
        </div>
    `;
}

// -------------------------
// 📤 EXPORTS & STYLING
// -------------------------

async function exportXlsx() {
    if (STATIC_MODE) {
        window.location.href = STATIC_XLSX_PATH;
        return;
    }

    const folder = document.getElementById("folder").value;

    const response = await fetch("/export-xlsx", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ folder })
    });

    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "accessibility_analysis.xlsx";
    a.click();
}

function ensureEngineBadgeStyles() {
    if (document.getElementById("engineBadgeStyles")) return;

    const style = document.createElement("style");
    style.id = "engineBadgeStyles";
    style.textContent = `
        .tool-label-with-engine {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            flex-wrap: wrap;
        }

        .engine-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.25rem;
            padding: 0.1rem 0.45rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 700;
            line-height: 1.4;
            background: #eef2f7;
            color: #1f2937;
            white-space: nowrap;
        }

        .engine-icon {
            font-size: 0.85rem;
            line-height: 1;
        }

        .engine-axe { background: #dbeafe; color: #1e3a8a; }
        .engine-htmlcs { background: #dcfce7; color: #166534; }
        .engine-ibm { background: #ede9fe; color: #5b21b6; }
        .engine-browser { background: #fef3c7; color: #92400e; }
        .engine-alfa { background: #fce7f3; color: #9d174d; }
        .engine-validator { background: #e0f2fe; color: #075985; }
        .engine-uuv { background: #ccfbf1; color: #115e59; }
        .engine-oobee { background: #f3e8ff; color: #6b21a8; }
        .engine-visual { background: #fee2e2; color: #991b1b; }
        .engine-keyboard { background: #f1f5f9; color: #334155; }
        .engine-at { background: #ecfccb; color: #3f6212; }
        .engine-pdf { background: #fce7f3; color: #be185d; }
        .engine-other { background: #e5e7eb; color: #374151; }

        .wcag-support-note {
            margin: 0.65rem 0 0;
            color: #526070;
            font-size: 0.85rem;
            line-height: 1.4;
        }
    `;
    document.head.appendChild(style);
}
// -------------------------
// 🚀 BOOTSTRAP
// -------------------------

document.addEventListener("DOMContentLoaded", async () => {
    ensureEngineBadgeStyles();

    if (JOB_BASE_PATH) {
        setStaticMode(true);
        await loadStaticAnalysis();
        return;
    }

    try {
        const res = await fetchWithRetry(STATIC_ANALYSIS_PATH, { method: "HEAD", cache: "no-store" });
        if (res.ok) {
            setStaticMode(true);
            await loadStaticAnalysis();
        } else {
            setStaticMode(false);
        }
    } catch (error) {
        setStaticMode(false);
    }
});