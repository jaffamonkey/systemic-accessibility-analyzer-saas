const fs = require('fs');
const path = require('path');

// Global list of keywords to identify parked or default servers
const parkedKeywords = [
  'domain for sale',
  'buy this domain',
  'this domain is registered',
  'domain name is reserved',
  'domeinnaam gereserveerd',
  'is for sale',
  'parked free',
  'welcome to nginx',
  'default server page'
];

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

// Expanded global list for extreme edge cases
const preflightKeywords = {
  parked: [
    'domain for sale', 'buy this domain', 'this domain is registered',
    'domain name is reserved', 'domeinnaam gereserveerd', 'is for sale', 'parked free',
    'welcome to nginx', 'default server page', 'apache2 ubuntu default page',
    'cgi-sys/defaultwebpage.cgi', 'this account has been suspended'
  ],
  wafChallenge: [
    'attention required! | cloudflare',
    'please wait while your request is being verified',
    'enable javascript and cookies to continue',
    'checking your browser before accessing'
  ],
  soft404: [
    '<title>404', '<title>page not found', '<title>not found'
  ]
};

async function preflightCheck(urls, reportsDir) {
  console.log(`\n--- Running Bulletproof Pre-Flight Check on ${urls.length} URLs ---`);

  const validUrls = [];
  const failedUrls = [];

  for (const url of urls) {
    try {
      // Added Accept headers to appear more like a real browser to WAFs
      const response = await fetch(url, {
        headers: {
          'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
          'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
          'Accept-Language': 'en-US,en;q=0.5'
        },
        signal: AbortSignal.timeout(10000),
        redirect: 'follow' // Explicitly follow HTTP redirects
      });

      // 1. Check HTTP Status
      if (!response.ok) {
        console.log(`❌ Failed [HTTP ${response.status}]: ${url}`);
        failedUrls.push({ url, reason: `HTTP ${response.status} ${response.statusText}` });
        continue;
      }

      // 2. Validate Content-Type (Prevent downloading huge PDFs or Images)
      const contentType = response.headers.get('content-type') || '';
      if (contentType && !contentType.includes('text/html') && !contentType.includes('text/plain')) {
        console.log(`⚠️ Invalid Payload [${contentType}]: ${url}`);
        failedUrls.push({ url, reason: `Invalid Content-Type: ${contentType}` });
        continue;
      }

      const text = (await response.text()).toLowerCase();

      // 3. Check for Parked & Default Pages
      if (preflightKeywords.parked.some(kw => text.includes(kw))) {
        console.log(`⚠️ Parked/Default: ${url}`);
        failedUrls.push({ url, reason: 'Parked, Default Page, or Suspended' });
        continue;
      }

      // 4. Check for WAF/Cloudflare Challenges
      // COMMENTED OUT SO PLAYWRIGHT CAN FIGHT THE SHIELD
      /*
      if (preflightKeywords.wafChallenge.some(kw => text.includes(kw))) {
        console.log(`⚠️ Bot Blocked (WAF): ${url}`);
        failedUrls.push({ url, reason: 'Cloudflare/WAF Challenge Page' });
        continue;
      }
      */

      // 5. Check for Soft 404s
      if (preflightKeywords.soft404.some(kw => text.includes(kw))) {
        console.log(`⚠️ Soft 404: ${url}`);
        failedUrls.push({ url, reason: 'Soft 404 (Page Not Found)' });
        continue;
      }

      let finalUrl = response.url;

      // 6. Catch HTML-level <meta refresh> redirects that `fetch` ignores
      const metaRefreshMatch = text.match(/<meta[^>]+http-equiv=["']?refresh["']?[^>]+content=["']?\d+;\s*url=([^"'>]+)["']?/i);

      if (metaRefreshMatch && metaRefreshMatch[1]) {
        let refreshUrl = metaRefreshMatch[1].replace(/&amp;/g, '&');
        try {
          // Resolve relative meta refresh URLs against the current domain
          finalUrl = new URL(refreshUrl, finalUrl).href;
          console.log(`🔄 Meta Refresh Found: ${url} -> ${finalUrl}`);
        } catch (e) {
          // Failsafe if the meta refresh URL is completely malformed
        }
      } else if (response.redirected) {
        console.log(`✅ HTTP Redirect & Live: ${url} -> ${finalUrl}`);
      } else {
        console.log(`✅ Live HTML: ${url}`);
      }

      validUrls.push(finalUrl);

    } catch (error) {
      // 7. Human-readable network error translation
      let reason = error.message;
      if (error.name === 'TimeoutError') reason = 'Connection Timed Out (10s)';
      else if (error.cause?.code === 'ENOTFOUND') reason = 'DNS Lookup Failed';
      else if (error.cause?.code === 'ECONNREFUSED') reason = 'Connection Refused';
      else if (error.cause?.code === 'CERT_HAS_EXPIRED') reason = 'SSL Certificate Expired';
      else if (error.cause?.code === 'UNABLE_TO_VERIFY_LEAF_SIGNATURE') reason = 'Invalid SSL Certificate';

      console.log(`❌ Unreachable: ${url} (${reason})`);
      failedUrls.push({ url, reason: reason });
    }
  }

  const uniqueValidUrls = [...new Set(validUrls)];

  if (failedUrls.length > 0 && reportsDir) {
    const failedLog = failedUrls.map(f => `${f.url} - ${f.reason}`).join('\n');
    const logPath = require('path').join(reportsDir, 'urls_failed_preflight.txt');
    require('fs').writeFileSync(logPath, failedLog);
  }

  console.log(`--- Pre-Flight Complete: ${uniqueValidUrls.length} bulletproof URLs remaining ---\n`);
  return uniqueValidUrls;
}

async function clickIfVisible(locator, timeout = 750) {
  try {
    const first = locator.first();
    if (await first.isVisible({ timeout })) {
      await first.click({ timeout: 2000 });
      return true;
    }
  } catch (_) { }

  return false;
}

async function dismissCookieBanner(page) {
  const selectors = [
    "#onetrust-accept-btn-handler",
    "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll",
    "#didomi-notice-agree-button",
    "#truste-consent-button",
    "#acceptCookies",
    "#accept-cookies",
    "#cookie-accept",
    ".cookie-accept",
    ".accept-cookies",
    ".eu-cookie-compliance-secondary-button",
    "button[aria-label='Accept cookies']",
    "button[aria-label='Accept all']",
    'input[type="submit"][value="Sounds good!"]',
    'input[type="submit"][value*="Accept" i]',
    'input[type="submit"][value*="Agree" i]',
    'input[type="submit"][value*="OK" i]',
    'input[type="submit"][value*="Got it" i]',
    'input[type="submit"][value*="Consent" i]',
    'input[type="submit"][value*="Sounds good" i]',
    'button.agree-button'
  ];

  for (const selector of selectors) {
    try {
      const button = page.locator(selector).first();
      if (await button.isVisible({ timeout: 500 })) {
        await button.click({ timeout: 2000 });
        await page.waitForTimeout(500);
        return true;
      }
    } catch { }
  }

  const texts = ["Accept", "Accept All", "Accept all", "Allow all", "I agree", "Agree", "OK", "Got it", "Continue", "Sounds good!"];

  for (const text of texts) {
    try {
      const button = page.getByRole("button", {
        name: new RegExp(`^${text}$`, "i")
      }).first();

      if (await button.isVisible({ timeout: 500 })) {
        await button.click({ timeout: 2000 });
        await page.waitForTimeout(500);
        return true;
      }
    } catch { }
  }

  return false;
}

async function defeatWafShield(page) {
  console.log("🛡️ Checking for WAF 'Press & Hold' shields...");
  
  try {
    // Cloudflare Turnstile usually wraps this in a specific iframe or shadow boundary, 
    // but a generic text locator is the best first attempt.
    const shieldButton = page.locator(':has-text("Press & Hold")').last();
    
    if (await shieldButton.isVisible({ timeout: 5000 })) {
      console.log("⚔️ Boss fight initiated: Press & Hold detected!");
      
      // We must get the exact coordinates to physically move the virtual mouse
      const box = await shieldButton.boundingBox();
      if (box) {
        // Calculate the absolute center of the button
        const x = box.x + (box.width / 2);
        const y = box.y + (box.height / 2);

        // 1. Move the mouse to the center (using steps to simulate human dragging)
        await page.mouse.move(x, y, { steps: 15 });
        
        // 2. Press the mouse down
        await page.mouse.down();
        console.log("Holding the line...");
        
        // 3. Hold for 10.5 seconds + a random human jitter of up to 1 second
        const holdTime = 10500 + Math.floor(Math.random() * 1000);
        await page.waitForTimeout(holdTime);
        
        // 4. Release!
        await page.mouse.up();
        console.log("Released! Waiting for WAF clearance...");
        
        // 5. Wait for the page to navigate or the shield to disappear
        await page.waitForTimeout(5000);
        return true;
      }
    }
  } catch (err) {
    // If it times out or doesn't exist, we just move on silently
  }
  
  return false;
}

function escapeRegExp(value) {
  return String(value).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

async function preparePage(page, url) {
  await page.goto(url, {
    waitUntil: "domcontentloaded",
    timeout: 120000
  });

  // --- NEW: Fight the WAF first ---
  try {
    const shieldDefeated = await defeatWafShield(page);
    if (shieldDefeated) {
      // If we fought a shield, we need to wait for the actual site to load afterwards
      await page.waitForLoadState("domcontentloaded", { timeout: 15000 });
    }
  } catch (err) {
    console.warn(`WAF shield logic failed: ${err.message || err}`);
  }

  try {
    await dismissCookieBanner(page);
  } catch (err) {
    console.warn(`Cookie banner dismissal skipped: ${err.message || err}`);
  }

  try {
    await page.waitForLoadState("networkidle", { timeout: 10000 });
  } catch {
    // Some pages never become network idle. That's fine.
  }

  await page.waitForTimeout(1000);
}

module.exports = {
  safeSlug,
  ensureJob,
  preflightCheck,
  dismissCookieBanner,
  preparePage,
};