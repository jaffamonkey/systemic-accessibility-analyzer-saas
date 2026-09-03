const fs = require('node:fs');
const path = require('node:path');
const puppeteer = require('puppeteer-extra');
const stealth = require('puppeteer-extra-plugin-stealth');
const pa11y = require('pa11y');

const { safeSlug } = require('../common/job_utils.cjs');

// Activate WAF Stealth Capabilities
puppeteer.use(stealth());

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) throw new Error('Usage: node run_pa11y_axe.js <job_dir>');

  const urlsFile = path.join(jobDir, 'input', 'urls.txt');
  const urls = fs.readFileSync(urlsFile, 'utf8').split(/\r?\n/).map(x => x.trim()).filter(Boolean);
  
  const reportsDir = path.join(jobDir, 'reports', 'pa11y-axe');
  fs.mkdirSync(reportsDir, { recursive: true });

  console.log('Launching stealth Puppeteer for Pa11y (Axe)...');
  const browser = await puppeteer.launch({ headless: true });

  try {
    for (const url of urls) {
      const base = safeSlug(url);
      const jsonPath = path.join(reportsDir, `${base}.json`);

      try {
        console.log(`Pa11y scanning (Axe): ${url}`);
        const results = await pa11y(url, {
          browser,
          runners: ['axe'],
          timeout: 120000
        });

        const payload = {
          tool: 'pa11y-axe',
          url,
          scanned_at: new Date().toISOString(),
          ...results
        };

        fs.writeFileSync(jsonPath, JSON.stringify(payload, null, 2), 'utf8');
        console.log(`  Saved: ${base}.json`);
      } catch (error) {
        console.error(`  Failed: ${url} - ${error.message}`);
        fs.writeFileSync(jsonPath, JSON.stringify({
          analyzer_error: true,
          tool: 'pa11y-axe',
          url,
          error: error.message,
          scanned_at: new Date().toISOString()
        }, null, 2), 'utf8');
      }
    }
  } finally {
    await browser.close();
  }
  console.log('Pa11y Axe scan complete.');
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});