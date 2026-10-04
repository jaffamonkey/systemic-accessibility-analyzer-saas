const { chromium } = require('@playwright/test');
const fs = require('fs');
const path = require('path');

function ensureJob(jobDir, toolDir) {
  const urlsPath = path.join(jobDir, 'input', 'urls.txt');
  const storageStatePath = path.join(jobDir, 'auth', 'storage_state.json');
  const reportsDir = path.join(jobDir, 'reports', toolDir);

  fs.mkdirSync(reportsDir, { recursive: true });

  if (!fs.existsSync(urlsPath)) {
    throw new Error(`urls.txt not found: ${urlsPath}`);
  }

  const urls = fs
    .readFileSync(urlsPath, 'utf-8')
    .split(/\r?\n/)
    .map((x) => x.trim())
    .filter(Boolean);

  return { urls, storageStatePath, reportsDir };
}

(async () => {
  const jobDir = process.argv[2];
  if (!jobDir) {
    console.error('[ERROR] No job directory provided. Usage: node run_dom_tree.js <job_dir>');
    process.exit(1);
  }

  let urls, storageStatePath, reportsDir;
  try {
    const job = ensureJob(jobDir, 'dom-tree');
    urls = job.urls;
    storageStatePath = job.storageStatePath;
    reportsDir = job.reportsDir;
  } catch (err) {
    console.error(`[ERROR] ${err.message}`);
    process.exit(1);
  }

  const hasStorageState = storageStatePath && fs.existsSync(storageStatePath);
  if (hasStorageState) {
    console.log(`[INFO] Using authentication storage state: ${storageStatePath}`);
  }

  console.log(`Starting DOM accessibility tree generation for ${urls.length} URLs...`);

  const browser = await chromium.launch({ headless: true });
  const contextOptions = {
    ignoreHTTPSErrors: true,
  };
  if (hasStorageState) {
    contextOptions.storageState = storageStatePath;
  }
  const context = await browser.newContext(contextOptions);

  const manifest = [];

  for (const url of urls) {
    const page = await context.newPage();
    const sanitizedTitle = url.replace(/https?:\/\//, '').replace(/[^a-zA-Z0-9]/g, '_');
    
    try {
      console.log(`Scanning: ${url}`);
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });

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