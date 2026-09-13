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

function getRuntimeEnv() {
    const env = { ...process.env };
    try {
        if (fs.existsSync('/nix/store')) {
            const findCmd = `find /nix/store -maxdepth 4 \\( -name "libXcursor.so.1" -o -name "libgbm.so.1" -o -name "libnspr4.so" -o -name "libnss3.so" \\) 2>/dev/null`;
            const result = execSync(findCmd, { encoding: 'utf8' }).trim();
            if (result) {
                const dirs = new Set();
                result.split('\n').forEach(p => dirs.add(path.dirname(p)));
                const nixLibPath = Array.from(dirs).join(':');
                env.LD_LIBRARY_PATH = env.LD_LIBRARY_PATH 
                    ? `${nixLibPath}:${env.LD_LIBRARY_PATH}` 
                    : nixLibPath;
            }
        }
    } catch (e) {
        // Fallback gracefully if resolution fails
    }
    return env;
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

            execSync(cmd, { stdio: "inherit", env: getRuntimeEnv() });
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