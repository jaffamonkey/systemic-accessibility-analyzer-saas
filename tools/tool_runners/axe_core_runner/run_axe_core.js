const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const AxeBuilder = require("@axe-core/playwright").default;
const { safeSlug, preparePage } = require('../common/job_utils.cjs');

function buildContextOptions(storageStatePath) {
  const options = {};
  if (storageStatePath && fs.existsSync(storageStatePath)) {
    options.storageState = storageStatePath;
    console.log(`axe-core using storage state: ${storageStatePath}`);
  } else {
    console.log("axe-core running without storage state for public job");
  }
  return options;
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) throw new Error("Usage: node run_axe_core.js <job_dir>");

  const urls = fs
    .readFileSync(path.join(jobDir, "input", "urls.txt"), "utf-8")
    .split(/\r?\n/)
    .map(x => x.trim())
    .filter(Boolean);

  const storageStatePath = path.join(jobDir, "auth", "storage_state.json");
  const reportsDir = path.join(jobDir, "reports", "axe-core");
  fs.mkdirSync(reportsDir, { recursive: true });

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext(buildContextOptions(storageStatePath));

  try {
    for (const url of urls) {
      const page = await context.newPage();
      try {
        await preparePage(page, url);
        await page.waitForTimeout(1500);

        const results = await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa", "wcag2aaa", "wcag21aaa"])
          .analyze();

        // Filter out the specific background color error from the incomplete array
        const filteredIncomplete = (results.incomplete || []).filter(item => {
          return item.id !== 'color-contrast' || !item.description?.includes("background color could not be determined");
        });

        const out = {
          tool: "axe-core",
          url,
          scanned_at: new Date().toISOString(),
          violations: results.violations || [],
          passes: results.passes || [],
          incomplete: filteredIncomplete, // Cleaned array
          inapplicable: results.inapplicable || []
        };

        fs.writeFileSync(
          path.join(reportsDir, `${safeSlug(url)}.json`),
          JSON.stringify(out, null, 2)
        );
      } catch (err) {
        fs.writeFileSync(
          path.join(reportsDir, `${safeSlug(url)}.json`),
          JSON.stringify(
            {
              tool: "axe-core",
              url,
              error: String(err && err.message ? err.message : err),
              scanned_at: new Date().toISOString()
            },
            null,
            2
          )
        );
      } finally {
        await page.close();
      }
    }
  } finally {
    await context.close();
    await browser.close();
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});