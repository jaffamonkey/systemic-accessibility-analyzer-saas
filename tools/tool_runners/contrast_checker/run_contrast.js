const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

function safeSlug(input) {
  return String(input || "")
    .replace(/^https?:\/\//i, "")
    .replace(/#/, "-")
    .replace(/[^a-zA-Z0-9._-]+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "")
    .toLowerCase();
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

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function writeJson(filePath, data) {
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), "utf8");
}

function appendLog(filePath, text) {
  fs.appendFileSync(filePath, text, "utf8");
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function getTopLevelMeta(reportJson, fallbackUrl) {
  if (Array.isArray(reportJson) && reportJson[0]) {
    return {
      url: reportJson[0].url || fallbackUrl,
      title: reportJson[0].title || fallbackUrl,
    };
  }

  return {
    url: reportJson?.url || fallbackUrl,
    title: reportJson?.title || fallbackUrl,
  };
}

function resolveContrastBinary() {
  const localBin = path.resolve(__dirname, "node_modules/.bin/contrastcheck");
  if (fs.existsSync(localBin)) return localBin;
  return "contrastcheck";
}

function buildToolCommand({ url, outputPath }) {
  return {
    command: resolveContrastBinary(),
    args: [
      url,
      "--json",
      "--output",
      outputPath,
      "--timeout",
      "60000"
    ],
  };
}

function runCommand(command, args, cwd) {
  const result = spawnSync(command, args, {
    cwd,
    encoding: "utf8",
    shell: false,
    timeout: 90000, 
    killSignal: 'SIGKILL' 
  });

  if (result.error && result.error.code === 'ETIMEDOUT') {
    result.error.message = "Scanner timed out waiting for page to load after 90 seconds.";
  }

  return {
    status: result.status,
    stdout: result.stdout || "",
    stderr: result.stderr || "",
    error: result.error || null,
  };
}

function tryParseJsonString(text) {
  const raw = String(text || "").trim();
  if (!raw) return null;

  try {
    return JSON.parse(raw);
  } catch {
    const firstBracket = raw.indexOf("[");
    const firstBrace = raw.indexOf("{");

    let start = -1;
    if (firstBracket >= 0 && firstBrace >= 0) {
      start = Math.min(firstBracket, firstBrace);
    } else if (firstBracket >= 0) {
      start = firstBracket;
    } else if (firstBrace >= 0) {
      start = firstBrace;
    }

    if (start >= 0) {
      const sliced = raw.slice(start);
      try {
        return JSON.parse(sliced);
      } catch {
        return null;
      }
    }

    return null;
  }
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) {
    throw new Error('Usage: node run_contrast.js <job_dir>');
  }

  let urls, storageStatePath, reportsDir;
  try {
    const job = ensureJob(jobDir, 'contrast-checker');
    urls = job.urls;
    storageStatePath = job.storageStatePath;
    reportsDir = job.reportsDir;
  } catch (err) {
    console.error(err.message);
    process.exit(1);
  }

  const manifestPath = path.join(reportsDir, 'manifest.json');
  const hasStorageState = storageStatePath && fs.existsSync(storageStatePath);
  if (hasStorageState) {
    console.log(`[INFO] Authentication storage state located at: ${storageStatePath}`);
  }

  const manifest = [];

  for (const url of urls) {
    const slug = safeSlug(url);
    const jsonPath = path.join(reportsDir, `${slug}.json`);
    const logPath = path.join(reportsDir, `${slug}-runlog.txt`);

    console.log(`Checking contrast for: ${url}`);

    fs.writeFileSync(logPath, `Starting contrast check for ${url}\n`, "utf8");

    const { command, args } = buildToolCommand({ url, outputPath: jsonPath });

    try {
      const result = runCommand(command, args, process.cwd());

      appendLog(logPath, `\n--- STDOUT ---\n${result.stdout}\n`);

      if (result.stderr) {
        appendLog(logPath, `\n--- STDERR ---\n${result.stderr}\n`);
      }

      if (result.error) {
        throw result.error;
      }

      const parsedJson = tryParseJsonString(result.stdout);

      if (result.status !== 0 && !parsedJson) {
        throw new Error(`Contrast tool exited with status ${result.status}: ${result.stderr.trim() || result.stdout.trim()}`);
      }

      if (parsedJson) {
        writeJson(jsonPath, parsedJson);

        const meta = getTopLevelMeta(parsedJson, url);

        manifest.push({
          page: slug,
          url: meta.url,
          title: meta.title,
          json: `${slug}.json`,
          report: `${slug}.json`,
          ok: true
        });
        console.log(`  Saved: ${slug}.json`);
      } else {
        throw new Error(`Failed to extract valid JSON from contrast tool stdout. Exit status: ${result.status}`);
      }
    } catch (error) {
      console.error(`  Failed: ${error.message}`);
      appendLog(logPath, `\n--- ERROR ---\n${error.message}\n`);

      writeJson(jsonPath, {
        analyzer_error: true,
        tool: "contrast-checker",
        url,
        error: error.message
      });

      manifest.push({
        page: slug,
        url,
        title: slug,
        json: `${slug}.json`,
        report: `${slug}.json`,
        ok: false,
        error: error.message
      });
    }

    writeJson(manifestPath, manifest);

    await sleep(1000);
  }

  console.log(`Done. Saved manifest to ${manifestPath}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});