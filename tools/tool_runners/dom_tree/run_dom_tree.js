const { chromium } = require('@playwright/test');
const fs = require('fs');
const path = require('path');

// Accept job directory from CLI argument (standard for your runner services)
const jobDir = process.argv[2];
if (!jobDir) {
  console.error('[ERROR] No job directory provided.');
  process.exit(1);
}

// Standardized job paths
const urlsFile = path.join(jobDir, 'input', 'urls.txt');
const reportsDir = path.join(jobDir, 'reports', 'dom-tree');

// Create output reports folder if missing
if (!fs.existsSync(reportsDir)) {
  fs.mkdirSync(reportsDir, { recursive: true });
}

(async () => {
  if (!fs.existsSync(urlsFile)) {
    console.error(`[ERROR] Missing input list at: ${urlsFile}`);
    process.exit(1);
  }
  
  const urls = fs.readFileSync(urlsFile, 'utf-8')
    .split('\n')
    .map(line => line.trim())
    .filter(line => line.length > 0);

  console.log(`Starting DOM accessibility tree generation for ${urls.length} URLs...`);

  // Browser context launch (auth state is handled by the parent service runner if needed)
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();

  const manifest = [];

  for (const url of urls) {
    const page = await context.newPage();
    const sanitizedTitle = url.replace(/https?:\/\//, '').replace(/[^a-zA-Z0-9]/g, '_');
    
    try {
      console.log(`Scanning: ${url}`);
      await page.goto(url, { waitUntil: 'networkidle' });

      const pageTitle = await page.title() || url;

      // Extract Semantic Accessibility Tree via DOM evaluation
      const accessibilityTree = await page.evaluate(() => {
        function getNodeInfo(el) {
          const role = el.getAttribute('role') || el.tagName.toLowerCase();
          const name = el.getAttribute('aria-label') || el.innerText?.trim().substring(0, 50) || '';
          const children = Array.from(el.children).map(getNodeInfo).filter(Boolean);
          return {
            role,
            name,
            tag: el.tagName.toLowerCase(),
            children: children.length > 0 ? children : undefined
          };
        }
        return getNodeInfo(document.body);
      });

      // Attach page-level metadata to root object
      accessibilityTree.title = pageTitle;
      accessibilityTree.url = url;

      // Save raw JSON tree file inside job reports folder
      const fileName = `${sanitizedTitle}_tree.json`;
      const jsonPath = path.join(reportsDir, fileName);
      fs.writeFileSync(jsonPath, JSON.stringify(accessibilityTree, null, 2));

      // Register in manifest for frontend explorers
      manifest.push({
        title: pageTitle,
        url: url,
        report: fileName
      });

      console.log(`   [SUCCESS] Saved JSON tree to ${fileName}`);

    } catch (err) {
      console.error(`   [ERROR] Failed to scan ${url}:`, err.message);
    } finally {
      await page.close();
    }
  }

  // Write index manifest file for frontend consumers
  fs.writeFileSync(
    path.join(reportsDir, 'manifest.json'),
    JSON.stringify(manifest, null, 2)
  );

  await browser.close();
  console.log(`\nScan complete! All JSON files and manifest generated in: ${reportsDir}`);
})();