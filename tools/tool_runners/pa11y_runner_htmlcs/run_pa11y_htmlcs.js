const fs = require('node:fs');
const path = require('node:path');
const puppeteer = require('puppeteer-extra');
const stealth = require('puppeteer-extra-plugin-stealth');
const pa11y = require('pa11y');

const { safeSlug, ensureJob } = require('../common/job_utils.cjs');

// Activate WAF Stealth Capabilities
puppeteer.use(stealth());

function readJsonIfExists(filePath) {
  if (!fs.existsSync(filePath)) return null;
  return JSON.parse(fs.readFileSync(filePath, 'utf8'));
}

function domainMatches(cookieDomain, hostname) {
  if (!cookieDomain || !hostname) return false;
  const normalizedCookieDomain = String(cookieDomain).replace(/^\./, '').toLowerCase();
  const normalizedHost = String(hostname).toLowerCase();
  return normalizedHost === normalizedCookieDomain || normalizedHost.endsWith(`.${normalizedCookieDomain}`);
}

function pathMatches(cookiePath, pathname) {
  const expectedPath = cookiePath || '/';
  const actualPath = pathname || '/';
  return actualPath.startsWith(expectedPath);
}

function isCookieExpired(cookie) {
  if (!cookie || cookie.expires === undefined || cookie.expires === null) return false;
  const expires = Number(cookie.expires);
  if (!Number.isFinite(expires) || expires <= 0) return false;
  return expires < Math.floor(Date.now() / 1000);
}

function buildCookieHeaderForUrl(cookies, targetUrl) {
  let parsed;
  try { parsed = new URL(targetUrl); } catch { return ''; }

  const matchingCookies = (cookies || []).filter((cookie) => {
    if (!cookie || !cookie.name || isCookieExpired(cookie)) return false;
    if (!domainMatches(cookie.domain, parsed.hostname)) return false;
    if (!pathMatches(cookie.path, parsed.pathname)) return false;
    if (cookie.secure && parsed.protocol !== 'https:') return false;
    return true;
  });

  return matchingCookies.map((cookie) => `${cookie.name}=${cookie.value}`).join('; ');
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) throw new Error('Usage: node run_pa11y_htmlcs.js <job_dir>');

  const { urls, storageStatePath, reportsDir } = ensureJob(jobDir, 'pa11y-htmlcs');
  const templateConfigPath = path.join(__dirname, 'pa11yconfig-template.json');
  
  let templateDefaults = {};
  if (fs.existsSync(templateConfigPath)) {
    templateDefaults = JSON.parse(fs.readFileSync(templateConfigPath, 'utf8')).defaults || {};
  }

  const storageState = readJsonIfExists(storageStatePath);
  const cookies = Array.isArray(storageState?.cookies) ? storageState.cookies : [];

  console.log('Launching stealth Puppeteer for Pa11y (HTMLCS)...');
  
  // Added standard Docker stability arguments
  const browser = await puppeteer.launch({ 
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox'] 
  });
  
  const manifest = [];

  try {
    const CONCURRENCY = 2; // Pa11y is heavy, chunk it to save memory
    for (let i = 0; i < urls.length; i += CONCURRENCY) {
      const chunk = urls.slice(i, i + CONCURRENCY);
      console.log(`Processing batch ${Math.floor(i / CONCURRENCY) + 1} (${chunk.length} URLs)...`);

      await Promise.all(chunk.map(async (url) => {
        const base = safeSlug(url);
        const jsonPath = path.join(reportsDir, `${base}.json`);
        const cookieHeader = buildCookieHeaderForUrl(cookies, url);
        
        let page;

        try {
          console.log(`Pa11y scanning (HTMLCS): ${url}`);
          
          // 1. WAF PRE-FLIGHT: Create the page and apply your custom cookies
          page = await browser.newPage();
          
          const extraHeaders = { ...(templateDefaults.headers || {}) };
          if (cookieHeader) extraHeaders.Cookie = cookieHeader;
          if (Object.keys(extraHeaders).length > 0) {
            await page.setExtraHTTPHeaders(extraHeaders);
          }

          // 2. Navigate and wait for the Cloudflare shield to clear
          await page.goto(url, { waitUntil: 'networkidle2', timeout: 30000 }).catch(() => {});
          await new Promise(r => setTimeout(r, 2000));

          // 3. Hand the warmed-up page directly over to Pa11y
          const options = {
            ...templateDefaults,
            browser,
            page, // <-- Crucial: Tells Pa11y not to open a new, blocked tab
            runners: ['htmlcs'],
            timeout: templateDefaults.timeout || 120000,
            headers: extraHeaders
          };

          const results = await pa11y(url, options);

          const payload = {
            tool: 'pa11y-htmlcs',
            url,
            scanned_at: new Date().toISOString(),
            ...results
          };

          fs.writeFileSync(jsonPath, JSON.stringify(payload, null, 2), 'utf8');
          console.log(`  Saved: ${base}.json`);
          manifest.push({ page: base, url, ok: true, report: `${base}.json` });
          
        } catch (error) {
          console.error(`  Failed: ${url} - ${error.message}`);
          const errorPayload = {
            analyzer_error: true,
            tool: 'pa11y-htmlcs',
            url,
            error: error.message,
            scanned_at: new Date().toISOString()
          };
          fs.writeFileSync(jsonPath, JSON.stringify(errorPayload, null, 2), 'utf8');
          manifest.push({ page: base, url, ok: false, error: error.message, report: `${base}.json` });
        } finally {
          // Prevent memory leaks during chunking
          if (page) await page.close().catch(() => {});
        }
      }));

      // Incrementally save the manifest
      fs.writeFileSync(path.join(reportsDir, 'manifest.json'), JSON.stringify(manifest, null, 2), 'utf8');
    }
  } finally {
    await browser.close();
  }
  console.log(`Pa11y HTMLCS scan complete. Manifest saved to ${path.join(reportsDir, 'manifest.json')}`);
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});