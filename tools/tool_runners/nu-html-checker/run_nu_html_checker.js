const fs = require("fs");
const path = require("path");
const os = require("os");
const { chromium } = require("playwright");
const { vnu } = require("vnu-jar");
const { safeSlug, ensureJob, preparePage } = require("../common/job_utils.cjs");

function writeJson(filePath, data) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), "utf8");
}

async function fetchHtml(url, storageStatePath) {
  const browser = await chromium.launch({ headless: true });
  const contextOptions = {
    ignoreHTTPSErrors: true,
    ...getDeviceContextOptions() // Inject here
  };

  if (storageStatePath && fs.existsSync(storageStatePath)) {
    contextOptions.storageState = storageStatePath;
  }
  const context = await browser.newContext(contextOptions);
  const page = await context.newPage();

  try {
    await preparePage(page, url);
    await page.waitForLoadState("networkidle").catch(() => { });
    return await page.evaluate(() => document.documentElement.outerHTML);
  } finally {
    await page.close();
    await context.close();
    await browser.close();
  }
}

async function runNuForUrl(url, reportsDir, storageStatePath) {
  const outPath = path.join(reportsDir, `${safeSlug(url)}.json`);
  let tmpFile = null;

  try {
    const html = await fetchHtml(url, storageStatePath);
    tmpFile = path.join(os.tmpdir(), `${safeSlug(url)}-${Date.now()}.html`);
    fs.writeFileSync(tmpFile, html, "utf8");

    // Invoke vnu via the package's built-in programmatic runner
    const rawOutput = await vnu.check([
      "--format",
      "json",
      "--skip-non-html",
      tmpFile
    ]);

    let parsed = {};
    try {
      parsed = JSON.parse(rawOutput || "{}");
    } catch (_) {
      parsed = { raw: rawOutput };
    }

    writeJson(outPath, {
      tool: "nu-html-checker",
      url,
      scanned_at: new Date().toISOString(),
      result: parsed
    });
  } catch (err) {
    writeJson(outPath, {
      tool: "nu-html-checker",
      url,
      scanned_at: new Date().toISOString(),
      error: err && err.message ? err.message : String(err)
    });
  } finally {
    if (tmpFile) {
      try { fs.unlinkSync(tmpFile); } catch (_) { }
    }
  }
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) throw new Error("Usage: node run_nu_html_checker.js <job_dir>");

  const { urls, storageStatePath, reportsDir } = ensureJob(jobDir, "nu-html-checker");

  for (const url of urls) {
    console.log(`Nu Html Checker scanning ${url}`);
    await runNuForUrl(url, reportsDir, storageStatePath);
  }
}

main().catch((err) => {
  console.error(err && err.stack ? err.stack : err);
  process.exit(1);
});