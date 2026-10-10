const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

// Import ONLY the preparePage helper from your common utils file
const { preparePage } = require("../common/job_utils.cjs");

function safeSlug(input) {
  return String(input || "")
    .replace(/^https?:\/\//i, "")
    .replace(/#/, "-")
    .replace(/[^a-zA-Z0-9._-]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "")
    .toLowerCase();
}

function readUrls(filePath) {
  return fs.readFileSync(filePath, "utf8").split(/\r?\n/).map(x => x.trim()).filter(Boolean);
}

function ensureDir(dirPath) {
  fs.mkdirSync(dirPath, { recursive: true });
}

function writeJson(filePath, data) {
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), "utf8");
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) throw new Error('Usage: node run_colorblind.js <job_dir>');

  const inputDir = path.join(jobDir, 'input');
  const urlsFile = path.join(inputDir, 'urls.txt');
  const reportsDir = path.join(jobDir, 'reports', 'colorblind-checker');
  const manifestPath = path.join(reportsDir, 'manifest.json');

  if (!fs.existsSync(urlsFile)) throw new Error(`urls.txt not found: ${urlsFile}`);
  ensureDir(reportsDir);

  const urls = readUrls(urlsFile);
  const manifest = [];

  const browser = await chromium.launch();
  const context = await browser.newContext();
  const page = await context.newPage();

  for (const url of urls) {
    const slug = safeSlug(url);
    console.log(`Generating full colorblind showcase for: ${url}`);
    
    try {
      // 1. Initial page load and cookie dismissal
      await preparePage(page, url);
      
      // 2. 📜 Force lazy-loaded elements to render by simulating human scrolling
      await page.evaluate(async () => {
        const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
        let currentScroll = 0;
        let lastHeight = document.body.scrollHeight;
        
        while (currentScroll < lastHeight) {
          window.scrollBy(0, 800);
          currentScroll += 800;
          await delay(150); // Pause briefly to let JS frameworks react
          lastHeight = document.body.scrollHeight; // Update in case new content injected
        }
        window.scrollTo(0, 0); // Zip back up to the top
      });

      // 3. Give the newly triggered network requests a moment to download assets
      await page.waitForTimeout(2000); 

      // 🛡️ Nuke any stubborn scroll-triggered cookie/consent banners from the DOM
      await page.evaluate(() => {
        const consentSelectors = [
          '#onetrust-consent-sdk', '#CybotCookiebotDialog', '#didomi-host',
          '.cookie-banner', '.gdpr-banner', '[id*="cookie" i]', '[class*="cookie" i]',
          '[aria-label*="cookie" i]'
        ];
        consentSelectors.forEach(sel => {
          document.querySelectorAll(sel).forEach(el => el.remove());
        });
      });

      await page.emulateMedia({ colorScheme: 'no-preference' });
      const session = await context.newCDPSession(page);

      // 1. Protanopia (Red-blind)
      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'protanopia' });
      const protaFile = `${slug}-protanopia.jpg`; 
      await page.screenshot({ 
        path: path.join(reportsDir, protaFile), 
        fullPage: true,
        type: 'jpeg', 
        quality: 90
      });

      // 2. Deuteranopia (Green-blind)
      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'deuteranopia' });
      const deutaFile = `${slug}-deuteranopia.jpg`; 
      await page.screenshot({ 
        path: path.join(reportsDir, deutaFile), 
        fullPage: true,
        type: 'jpeg', 
        quality: 90 
      });

      // 3. Tritanopia (Blue-blind)
      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'tritanopia' });
      const tritaFile = `${slug}-tritanopia.jpg`; 
      await page.screenshot({ 
        path: path.join(reportsDir, tritaFile), 
        fullPage: true,
        type: 'jpeg', 
        quality: 90 
      });

      // 4. Achromatopsia (Grayscale / Monochromacy)
      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'achromatopsia' });
      const achroFile = `${slug}-achromatopsia.jpg`; 
      await page.screenshot({ 
        path: path.join(reportsDir, achroFile), 
        fullPage: true,
        type: 'jpeg', 
        quality: 90 
      });

      // Reset for the next URL in the loop
      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'none' });

      manifest.push({
        page: slug,
        url: url,
        title: await page.title(),
        protanopia: protaFile,
        deuteranopia: deutaFile,
        tritanopia: tritaFile,
        achromatopsia: achroFile,
        ok: true
      });
      
      console.log(`  Saved all 4 variations for: ${slug}`);
    } catch (error) {
      console.error(`  Failed: ${error.message}`);
      manifest.push({
        page: slug,
        url: url,
        title: slug,
        ok: false,
        error: error.message
      });
    }
    // Incrementally save the manifest
    writeJson(manifestPath, manifest);
  }

  await browser.close();
  console.log(`Done. Saved manifest to ${manifestPath}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});