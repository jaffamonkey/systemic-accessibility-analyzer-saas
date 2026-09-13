require("reflect-metadata");

const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

function safeSlug(input) {
    return String(input || "")
        .replace(/^https?:\/\//i, "")
        .replace(/[^a-zA-Z0-9._-]+/g, "-")
        .replace(/-+/g, "-")
        .replace(/^-|-$/g, "");
}

function ensureSystemDependencies() {
    const missingLibPath = "/usr/lib/x86_64-linux-gnu/libXcursor.so.1";
    if (!fs.existsSync(missingLibPath)) {
        try {
            console.log("📦 Provisioning missing browser runtime dependencies locally...");
            execSync(
                "apt-get update -y && apt-get install -y libxcursor1 libxss1 libxi6 libxtst6 libxrandr2 libxcomposite1 libxdamage1 libxfixes3 libx11-xcb1 libatk-bridge2.0-0 libgtk-3-0 libnss3 libnspr4 libasound2 libgbm1 fonts-liberation",
                { stdio: "inherit" }
            );
            console.log("✅ Runtime dependencies installed successfully.\n");
        } catch (err) {
            console.warn("⚠️ Could not auto-install system dependencies via apt-get:", err.message);
        }
    }
}

function upgradePuppeteerForModernJS(toolDir) {
    try {
        console.log("🔄 Upgrading Puppeteer in tool directory to support modern JavaScript syntax...");
        execSync("npm install puppeteer@latest", { cwd: toolDir, stdio: "inherit" });
        console.log("✅ Puppeteer upgraded successfully.\n");
    } catch (err) {
        console.warn("⚠️ Could not upgrade puppeteer automatically:", err.message);
    }
}

function patchSandboxIfNeeded() {
    try {
        const puppeteerDir = path.join(__dirname, "node_modules", "puppeteer");
        if (!fs.existsSync(puppeteerDir)) return;

        const walkSync = (dir, fileList = []) => {
            fs.readdirSync(dir).forEach(file => {
                const filePath = path.join(dir, file);
                if (fs.statSync(filePath).isDirectory()) {
                    walkSync(filePath, fileList);
                } else if (filePath.endsWith('.js')) {
                    fileList.push(filePath);
                }
            });
            return fileList;
        };

        const jsFiles = walkSync(puppeteerDir);
        let patchedCount = 0;

        for (const file of jsFiles) {
            let content = fs.readFileSync(file, "utf8");
            let modified = false;

            if (content.includes("--disable-background-networking") && !content.includes("--no-sandbox")) {
                content = content.replace(
                    /['"]--disable-background-networking['"]/,
                    "'--no-sandbox', '--disable-setuid-sandbox', '--disable-background-networking'"
                );
                modified = true;
            }

            if (modified) {
                fs.writeFileSync(file, content, "utf8");
                patchedCount++;
            }
        }
        if (patchedCount > 0) {
            console.log(`🔓 Sandbox patching complete. Total files patched: ${patchedCount}\n`);
        }
    } catch (e) {
        console.warn("⚠️ Could not patch Puppeteer sandbox:", e.message);
    }
}

function main() {
    const jobDir = process.argv[2];
    if (!jobDir) throw new Error("Usage: node run_accessibility_insights.js <job_dir>");

    ensureSystemDependencies();

    const toolDir = path.join(__dirname, "node_modules", "accessibility-insights-scan");
    if (fs.existsSync(toolDir)) {
        upgradePuppeteerForModernJS(toolDir);
    }

    patchSandboxIfNeeded();

    const inputFile = path.join(jobDir, "input", "urls.txt");
    if (!fs.existsSync(inputFile)) {
        throw new Error(`Error: File not found at ${inputFile}`);
    }

    const urls = fs
        .readFileSync(inputFile, "utf-8")
        .split(/\r?\n/)
        .map(x => x.trim())
        .filter(Boolean);

    const reportsDir = path.join(jobDir, "reports", "accessibility-insights");
    fs.mkdirSync(reportsDir, { recursive: true });

    console.log(`Found ${urls.length} URLs to scan with Accessibility Insights.\n`);

    for (let i = 0; i < urls.length; i++) {
        const url = urls[i];
        console.log(`[${i + 1}/${urls.length}] Scanning: ${url}...`);

        const slug = safeSlug(url) || "report";
        const reportFile = path.join(reportsDir, `${slug}.json`);

        try {
            const cmd = `npx accessibility-insights-scan --url "${url}" --output "${reportsDir}" --silentMode true`;

            execSync(cmd, { stdio: "inherit", env: process.env });
            console.log(`✅ Scan finished for ${url}!`);
        } catch (err) {
            console.error(`💥 Unexpected error scanning ${url}:`, err.message);
            fs.writeFileSync(
                reportFile,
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

main();