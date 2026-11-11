import fs from "fs";
import path from "path";
import { chromium } from "playwright";
import { Audit, Rules } from "@siteimprove/alfa-test-utils";
import { Playwright } from "@siteimprove/alfa-playwright";
import { createRequire } from "module";

const require = createRequire(import.meta.url);
const { safeSlug, ensureJob, preparePage, getDeviceContextOptions } = require("../common/job_utils.cjs");

function writeJson(filePath, data) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), "utf8");
}

function buildContextOptions(storageStatePath) {
  // Merge the dynamic device options here
  const options = { 
    ignoreHTTPSErrors: true, 
    ...getDeviceContextOptions() 
  };
  
  if (storageStatePath && fs.existsSync(storageStatePath)) {
    options.storageState = storageStatePath;
  }
  return options;
}

async function runAlfaForUrl(context, url, reportsDir) {
  const page = await context.newPage();
  const outPath = path.join(reportsDir, `${safeSlug(url)}.json`);

  try {
    await preparePage(page, url);

    const documentHandle = await page.evaluateHandle(() => window.document);
    const alfaPage = await Playwright.toPage(documentHandle);

    // Run audit using built-in WCAG AA rule filters
    const alfaResult = await Audit.run(alfaPage, {
      rules: { include: Rules.aaFilter }
    });

    // Serialize result to clean JSON
    const reportJson = alfaResult.toJSON ? alfaResult.toJSON() : alfaResult;

    writeJson(outPath, {
      tool: "alfa",
      url,
      scanned_at: new Date().toISOString(),
      result: reportJson
    });
  } catch (err) {
    writeJson(outPath, {
      tool: "alfa",
      url,
      scanned_at: new Date().toISOString(),
      error: err?.message || String(err),
      stack: err?.stack || null
    });
  } finally {
    await page.close();
  }
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) throw new Error("Usage: node run_alfa.js <job_dir>");

  const { urls, storageStatePath, reportsDir } = ensureJob(jobDir, "alfa");

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext(buildContextOptions(storageStatePath));

  try {
    for (const url of urls) {
      console.log(`Alfa scanning ${url}`);
      await runAlfaForUrl(context, url, reportsDir);
    }
  } finally {
    await context.close();
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err?.stack || err);
  process.exit(1);
});