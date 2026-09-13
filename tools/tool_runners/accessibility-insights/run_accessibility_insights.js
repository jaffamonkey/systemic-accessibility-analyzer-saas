require("reflect-metadata");

const fs = require("fs");
const path = path = require("path");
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

function patchSandboxIfNeeded() {
    try {
        const launcherPath = path.join(__dirname, "node_modules", "puppeteer", "lib", "launcher", "Launcher.js");
        if (fs.existsSync(launcherPath)) {
            let content = fs.readFileSync(launcherPath, "utf8");
            if (!content.includes("--no-sandbox")) {
                const target = "static async launch(options = {}) {";
                const replacement = "static async launch(options = {}) {\n    options.args = options.args || [];\n    if (!options.args.includes('--no-sandbox')) options.args.push('--no-sandbox');\n    if (!options.args.includes('--disable-setuid-sandbox')) options.args.push('--disable-setuid-sandbox');";
                if (content.includes(target)) {
                    content = content.replace(target, replacement);
                    fs.writeFileSync(launcherPath, content, "utf8");
                    console.log("🔓 Patched Puppeteer Launcher for root execution (--no-sandbox).\n");
                }
            }
        }
    } catch (e) {
        console.warn("⚠️ Could not patch Puppeteer launcher:", e.message);
    }
}

function main() {
    const jobDir = process.argv[2];
    if (!jobDir) throw new Error("Usage: node run_accessibility_insights.js <job_dir>");

    ensureSystemDependencies();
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