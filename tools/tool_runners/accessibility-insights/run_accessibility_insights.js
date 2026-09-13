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

function main() {
    const jobDir = process.argv[2];
    if (!jobDir) throw new Error("Usage: node run_accessibility_insights.js <job_dir>");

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

            // Force Puppeteer to use the system-installed chromium package instead of its bundled binary
            const modifiedEnv = {
                ...process.env,
                PUPPETEER_EXECUTABLE_PATH: "/usr/bin/chromium"
            };

            execSync(cmd, { stdio: "inherit", env: modifiedEnv });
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