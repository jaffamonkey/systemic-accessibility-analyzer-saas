const { chromium } = require('@playwright/test');
const fs = require('fs');
const path = require('path');

// Accept job directory from CLI argument
const jobDir = process.argv[2];
if (!jobDir) {
  console.error('[ERROR] No job directory provided.');
  process.exit(1);
}

// File paths setup (fully aligned)
const inputDir = path.join(jobDir, 'input');
const urlsFile = path.join(inputDir, 'urls.txt');
const reportsDir = path.join(jobDir, 'reports', 'dom-tree');
const storageStatePath = path.join(jobDir, 'input', 'storageState.json'); // Optional auth state

// Create output folder if missing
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

  const browser = await chromium.launch({ headless: true });
  const contextOptions = fs.existsSync(storageStatePath) ? { storageState: storageStatePath } : {};
  const context = await browser.newContext(contextOptions);

  const manifest = [];

  for (const url of urls) {
    const page = await context.newPage();
    const sanitizedTitle = url.replace(/https?:\/\//, '').replace(/[^a-zA-Z0-9]/g, '_');
    
    try {
      console.log(`Scanning: ${url}`);
      await page.goto(url, { waitUntil: 'networkidle' });

      const pageTitle = await page.title() || url;

      // Extract Semantic Accessibility Tree via DOM evaluation (Bulletproofed)
      const accessibilityTree = await page.evaluate(() => {
        const ignoreTags = new Set(['script', 'style', 'link', 'meta', 'noscript']);

        function getNodeInfo(el) {
          if (!el || el.nodeType !== 1) return null; // Ensure it's a valid Element node

          const tag = (el.tagName || '').toLowerCase();
          
          if (ignoreTags.has(tag)) {
            return null;
          }

          let name = '';
          try {
            name = el.getAttribute('aria-label') || (el.innerText ? el.innerText.trim().substring(0, 50) : '');
          } catch (e) {
            name = ''; // Fallback gracefully if innerText throws a layout exception
          }

          const role = el.getAttribute('role') || tag;
          
          const children = el.children ? Array.from(el.children)
            .map(getNodeInfo)
            .filter(Boolean) : [];

          return {
            role,
            name,
            tag,
            children: children.length > 0 ? children : undefined
          };
        }

        return document.body ? getNodeInfo(document.body) : { role: 'document', name: 'Empty body', children: [] };
      });

      // Attach page-level metadata to root object
      accessibilityTree.title = pageTitle;
      accessibilityTree.url = url;

      // Save raw JSON tree file
      const fileName = `${sanitizedTitle}_tree.json`;
      const jsonPath = path.join(reportsDir, fileName);
      fs.writeFileSync(jsonPath, JSON.stringify(accessibilityTree, null, 2));

      // Register in manifest for UI consumption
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

  // Write index manifest file for frontend explorers
  fs.writeFileSync(
    path.join(reportsDir, 'manifest.json'),
    JSON.stringify(manifest, null, 2)
  );

  await browser.close();
  console.log(`\nScan complete! All JSON files and manifest generated in: ${reportsDir}`);
})();