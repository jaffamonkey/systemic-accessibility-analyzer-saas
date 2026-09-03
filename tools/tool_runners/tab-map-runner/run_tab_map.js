const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth');
const fs = require('node:fs');
const path = require('node:path');
const sharp = require('sharp');
const { preparePage } = require('../common/job_utils.cjs');

chromium.use(stealth());
const require = createRequire(import.meta.url);
const { preparePage } = require('../common/job_utils.cjs');

function safeSlug(input) {
  return String(input || '')
    .replace(/^https?:\/\//i, '')
    .replace(/[^a-zA-Z0-9._-]+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '');
}

function ensureJob(jobDir, toolDir) {
  const urlsPath = path.join(jobDir, 'input', 'urls.txt');
  const storageStatePath = path.join(jobDir, 'auth', 'storage_state.json');
  const reportsDir = path.join(jobDir, 'reports', toolDir);
  const visualPreviewDir = path.join(jobDir, 'reports', 'visual-preview');

  fs.mkdirSync(reportsDir, { recursive: true });
  fs.mkdirSync(visualPreviewDir, { recursive: true });

  if (!fs.existsSync(urlsPath)) {
    throw new Error(`urls.txt not found: ${urlsPath}`);
  }

  const urls = fs
    .readFileSync(urlsPath, 'utf-8')
    .split(/\r?\n/)
    .map((x) => x.trim())
    .filter(Boolean);

  return { urls, storageStatePath, reportsDir, visualPreviewDir };
}

async function waitForPageToSettle(page) {
  await page.waitForLoadState('domcontentloaded', { timeout: 15000 }).catch(() => { });
  await page.waitForLoadState('networkidle', { timeout: 20000 }).catch(() => { });

  await page.evaluate(async () => {
    if (document.fonts && document.fonts.ready) {
      await document.fonts.ready.catch(() => { });
    }
  }).catch(() => { });

  const selectors = [
    '[aria-busy="true"]',
    '.loading',
    '.spinner',
    '.loader',
    '[data-loading="true"]',
  ];

  for (const selector of selectors) {
    await page.locator(selector).first().waitFor({
      state: 'hidden',
      timeout: 3000,
    }).catch(() => { });
  }

  await page.waitForTimeout(1500);
}

function escapeXml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&apos;');
}

function buildOverlaySvg(width, height, focusable) {
  const parts = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">`
  ];

  for (let i = 0; i < focusable.length; i++) {
    const item = focusable[i];
    const { left, top, width: w, height: h } = item.rect;
    const x = Math.max(0, left);
    const y = Math.max(0, top);
    const boxWidth = Math.max(1, w);
    const boxHeight = Math.max(1, h);

    parts.push(`<rect x="${x}" y="${y}" width="${boxWidth}" height="${boxHeight}" fill="none" stroke="#2563eb" stroke-width="2" />`);
    parts.push(`<circle cx="${x}" cy="${y}" r="10" fill="#2563eb" />`);
    parts.push(`<text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="central" font-family="Arial, sans-serif" font-size="12" font-weight="700" fill="#ffffff">${escapeXml(i + 1)}</text>`);

    if (i < focusable.length - 1) {
      const next = focusable[i + 1].rect;
      const x1 = x + boxWidth / 2;
      const y1 = y + boxHeight / 2;
      const x2 = next.left + next.width / 2;
      const y2 = next.top + next.height / 2;

      parts.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#2563eb" stroke-width="2" stroke-dasharray="5,5" />`);
    }
  }

  parts.push(`</svg>`);
  return parts.join('');
}

async function collectTabMapData(page) {
  return await page.evaluate(() => {
    const selector = 'a[href], button, input, select, textarea, [tabindex], [contenteditable="true"]';

    function isFocusable(el, doc) {
      const rawTabIndex = el.getAttribute('tabindex');
      const tabIndex = rawTabIndex === null ? 0 : parseInt(rawTabIndex || '0', 10);
      const style = doc.defaultView.getComputedStyle(el);
      const rect = el.getBoundingClientRect();

      const isVisible = rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
      return tabIndex >= 0 && isVisible && !el.hasAttribute('disabled');
    }

    function collectFocusableFromDocument(doc, offsetX = 0, offsetY = 0, source = 'document') {
      return Array.from(doc.querySelectorAll(selector))
        .filter((el) => isFocusable(el, doc))
        .map((el) => {
          const rect = el.getBoundingClientRect();
          const rawTabIndex = el.getAttribute('tabindex');
          return {
            tabIndex: rawTabIndex === null ? 0 : parseInt(rawTabIndex || '0', 10),
            rect: { left: rect.left + offsetX, top: rect.top + offsetY, width: rect.width, height: rect.height },
            source,
          };
        });
    }

    const frameInfo = { frameCount: 0, sameOriginFrameCount: 0, crossOriginFrameCount: 0 };
    let focusable = collectFocusableFromDocument(document, window.scrollX, window.scrollY, 'document');

    const frameElements = Array.from(document.querySelectorAll('frame, iframe'));
    frameInfo.frameCount = frameElements.length;

    for (const frameEl of frameElements) {
      try {
        const frameDoc = frameEl.contentDocument;
        if (!frameDoc || !frameEl.contentWindow) {
          frameInfo.crossOriginFrameCount += 1;
          continue;
        }

        const frameRect = frameEl.getBoundingClientRect();
        frameInfo.sameOriginFrameCount += 1;

        const frameItems = Array.from(frameDoc.querySelectorAll(selector))
          .filter((el) => isFocusable(el, frameDoc))
          .map((el) => {
            const rect = el.getBoundingClientRect();
            const rawTabIndex = el.getAttribute('tabindex');
            return {
              tabIndex: rawTabIndex === null ? 0 : parseInt(rawTabIndex || '0', 10),
              rect: {
                left: rect.left + frameRect.left + window.scrollX,
                top: rect.top + frameRect.top + window.scrollY,
                width: rect.width,
                height: rect.height,
              },
              source: 'frame',
            };
          });

        focusable = focusable.concat(frameItems);
      } catch {
        frameInfo.crossOriginFrameCount += 1;
      }
    }

    focusable = focusable.sort((a, b) => {
      if (a.tabIndex > 0 && b.tabIndex > 0) return a.tabIndex - b.tabIndex;
      if (a.tabIndex > 0) return -1;
      if (b.tabIndex > 0) return 1;
      return 0;
    });

    return {
      title: document.title || '',
      focusable,
      focusableCount: focusable.length,
      frameCount: frameInfo.frameCount,
      sameOriginFrameCount: frameInfo.sameOriginFrameCount,
      crossOriginFrameCount: frameInfo.crossOriginFrameCount,
      pageWidth: Math.max(document.documentElement.scrollWidth, document.body ? document.body.scrollWidth : 0, window.innerWidth),
      pageHeight: Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0, window.innerHeight),
    };
  });
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) {
    throw new Error('Usage: node run_tab_map.js <job_dir>');
  }

  const { urls, storageStatePath, reportsDir, visualPreviewDir } = ensureJob(jobDir, 'tab-map');
  const hasStorageState = storageStatePath && fs.existsSync(storageStatePath);

  const manifest = [];
  const browser = await chromium.launch({ headless: true });

  async function processUrl(url) {
    const contextOptions = {
      ignoreHTTPSErrors: true,
      viewport: { width: 1440, height: 1200 },
    };

    if (hasStorageState) {
      contextOptions.storageState = storageStatePath;
    }

    const context = await browser.newContext(contextOptions);
    const page = await context.newPage();
    const base = safeSlug(url);
    const capturedAt = new Date().toISOString();

    try {
      console.log(`Generating visual preview and tab map: ${url}`);

      // Defeat the WAF and dismiss cookies via the central utility
      await preparePage(page, url);

      console.log(`Landed on: ${page.url()}`);
      
      await waitForPageToSettle(page);
      const tabData = await collectTabMapData(page);

      const screenshotBuffer = await page.screenshot({
        fullPage: true,
        type: 'jpeg',
        quality: 80
      });

      const overlaySvg = buildOverlaySvg(tabData.pageWidth, tabData.pageHeight, tabData.focusable);

      const finalJpegBuffer = await sharp(screenshotBuffer)
        .composite([{ input: Buffer.from(overlaySvg), top: 0, left: 0 }])
        .jpeg({ quality: 80 })
        .toBuffer();

      const previewPath = path.join(visualPreviewDir, `${base}.jpg`);
      const imgPath = path.join(reportsDir, `${base}.jpg`);
      const jsonPath = path.join(reportsDir, `${base}.json`);

      fs.writeFileSync(previewPath, screenshotBuffer);
      fs.writeFileSync(imgPath, finalJpegBuffer);

      const payload = {
        tool: 'tab-map',
        url,
        landed_url: page.url(),
        title: tabData.title,
        page: base,
        captured_at: capturedAt,
        focusable_count: tabData.focusableCount,
        frame_count: tabData.frameCount ?? 0,
        same_origin_frame_count: tabData.sameOriginFrameCount ?? 0,
        cross_origin_frame_count: tabData.crossOriginFrameCount ?? 0,
        preview_dir: 'visual-preview',
        json: path.basename(jsonPath),
        consent_actions: [], // Passed by preparePage
        image: path.basename(imgPath),
        preview_image: path.basename(previewPath),
      };

      fs.writeFileSync(jsonPath, JSON.stringify(payload, null, 2), 'utf8');
      manifest.push(payload);
      console.log(`Saved tab map: ${imgPath}`);
    } catch (error) {
      const errorPath = path.join(reportsDir, `${base}.json`);
      const errorPayload = {
        analyzer_error: true,
        tool: 'tab-map',
        url,
        page: base,
        captured_at: capturedAt,
        error: error instanceof Error ? error.message : String(error),
        error_type: error instanceof Error ? error.name : 'Error',
      };
      fs.writeFileSync(errorPath, JSON.stringify(errorPayload, null, 2), 'utf8');
      manifest.push(errorPayload);
      console.error(`Failed visual/tab map for ${url}: ${error.message || String(error)}`);
    } finally {
      await page.close().catch(() => { });
      await context.close().catch(() => { });
    }
  }

  try {
    const CONCURRENCY = 2;
    for (let i = 0; i < urls.length; i += CONCURRENCY) {
      const chunk = urls.slice(i, i + CONCURRENCY);
      console.log(`Processing batch ${Math.floor(i / CONCURRENCY) + 1} (${chunk.length} URLs)...`);

      await Promise.all(chunk.map(url => processUrl(url)));

      const manifestPath = path.join(reportsDir, 'manifest.json');
      fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2), 'utf8');
    }
    console.log(`Saved final tab map manifest: ${path.join(reportsDir, 'manifest.json')}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});