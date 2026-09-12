require("reflect-metadata");

const fs = require("fs");
const path = require("path");
const { AiScanner } = require("accessibility-insights-scan");

function safeSlug(input) {
  return String(input || "")
    .replace(/^https?:\/\//i, "")
    .replace(/[^a-zA-Z0-9._-]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "");
}

function checkStorageState(storageStatePath) {
  if (storageStatePath && fs.existsSync(storageStatePath)) {
    console.log(`accessibility-insights using storage state: ${storageStatePath}`);
    return true;
  } else {
    console.log("accessibility-insights running without storage state for public job");
    return false;
  }
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) throw new Error("Usage: node run_accessibility_insights.js <job_dir>");

  const inputFile = path.join(jobDir, "input", "urls.txt");
  if (!fs.existsSync(inputFile)) {
    throw new Error(`Error: File not found at ${inputFile}`);
  }

  const urls = fs
    .readFileSync(inputFile, "utf-8")
    .split(/\r?\n/)
    .map(x => x.trim())
    .filter(Boolean);

  const storageStatePath = path.join(jobDir, "auth", "storage_state.json");
  checkStorageState(storageStatePath);

  const reportsDir = path.join(jobDir, "reports", "accessibility-insights");
  fs.mkdirSync(reportsDir, { recursive: true });

  console.log(`Found ${urls.length} URLs to scan with Accessibility Insights.\n`);

  const scanner = new AiScanner();

  for (let i = 0; i < urls.length; i++) {
    const url = urls[i];
    console.log(`[${i + 1}/${urls.length}] Scanning: ${url}...`);

    try {
      const scanOptions = {
        url: url,
        output: reportsDir,
      };

      const result = await scanner.scan(scanOptions);

      if (result && result.scanFailed) {
        console.error(`❌ Scan failed for ${url}: ${result.errorOutput}`);
        fs.writeFileSync(
          path.join(reportsDir, `${safeSlug(url)}.json`),
          JSON.stringify(
            {
              tool: "accessibility-insights",
              url,
              error: result.errorOutput || "Scan failed",
              scanned_at: new Date().toISOString()
            },
            null,
            2
          )
        );
      } else {
        console.log(`✅ Scan finished for ${url}!`);
      }
    } catch (err) {
      console.error(`💥 Unexpected error scanning ${url}:`, err.message);
      fs.writeFileSync(
        path.join(reportsDir, `${safeSlug(url)}.json`),
        JSON.stringify(
          {
            tool: "accessibility-insights",
            url,
            error: String(err && err.message ? err.message : err),
            scanned_at: new Date().toISOString()
          },
          null,
          2
        )
      );
    }
    console.log("-".repeat(50));
  }

  console.log("Accessibility Insights batch scanning sequence complete.");
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});