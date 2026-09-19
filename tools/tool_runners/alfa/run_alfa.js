import fs from "fs";
import path from "path";
import { chromium } from "playwright";
import { Audit } from "@siteimprove/alfa-test-utils";
import Rules from "@siteimprove/alfa-rules";
import { Playwright } from "@siteimprove/alfa-playwright";
import { createRequire } from "module";

const require = createRequire(import.meta.url);
const { safeSlug, ensureJob, preparePage } = require("../common/job_utils.cjs");

function writeJson(filePath, data) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), "utf8");
}

function buildContextOptions(storageStatePath) {
  const options = { ignoreHTTPSErrors: true };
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

    // Bind rule set to page model & evaluate rules
    const rulesList = Array.from(Rules.values ? Rules.values() : Rules);
    const audit = Audit.of(alfaPage, rulesList);
    const outcomes = await audit.evaluate();

    // Convert outcomes to serializable JSON objects
    const jsonOutcomes = Array.from(outcomes).map((outcome) => outcome.toJSON());

    writeJson(outPath, {
      tool: "alfa",
      url,
      scanned_at: new Date().toISOString(),
      result: jsonOutcomes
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