const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright-extra");
const stealth = require("puppeteer-extra-plugin-stealth");

const { preparePage } = require("../common/job_utils.cjs");

chromium.use(stealth());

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
      await preparePage(page, url);
      
      await page.evaluate(async () => {
        const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
        let currentScroll = 0;
        let lastHeight = document.body.scrollHeight;
        
        while (currentScroll < lastHeight) {
          window.scrollBy(0, 800);
          currentScroll += 800;
          await delay(150); 
          lastHeight = document.body.scrollHeight; 
        }
        window.scrollTo(0, 0); 
      });

      await page.waitForTimeout(2000); 

      await page.emulateMedia({ colorScheme: 'no-preference' });
      const session = await context.newCDPSession(page);

      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'protanopia' });
      const protaFile = `${slug}-protanopia.jpg`; 
      await page.screenshot({ path: path.join(reportsDir, protaFile), fullPage: true, type: 'jpeg', quality: 90 });

      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'deuteranopia' });
      const deutaFile = `${slug}-deuteranopia.jpg`; 
      await page.screenshot({ path: path.join(reportsDir, deutaFile), fullPage: true, type: 'jpeg', quality: 90 });

      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'tritanopia' });
      const tritaFile = `${slug}-tritanopia.jpg`; 
      await page.screenshot({ path: path.join(reportsDir, tritaFile), fullPage: true, type: 'jpeg', quality: 90 });

      await session.send('Emulation.setEmulatedVisionDeficiency', { type: 'achromatopsia' });
      const achroFile = `${slug}-achromatopsia.jpg`; 
      await page.screenshot({ path: path.join(reportsDir, achroFile), fullPage: true, type: 'jpeg', quality: 90 });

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
      manifest.push({ page: slug, url: url, title: slug, ok: false, error: error.message });
    }
    writeJson(manifestPath, manifest);
  }

  await browser.close();
  console.log(`Done. Saved manifest to ${manifestPath}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});