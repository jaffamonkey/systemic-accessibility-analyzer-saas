import fs from 'node:fs';
import path from 'node:path';
import { DEFAULT_MODEL, renderHtmlReport, scan, ScanError } from 'a11yhawk';

// Import shared utilities from your CommonJS utils file
import utils from '../common/job_utils.cjs';
const { safeSlug, ensureJob, preflightCheck } = utils;

async function runOneUrl(url, reportsDir) {
  const base = safeSlug(url);
  const jsonPath = path.join(reportsDir, `${base}.json`);

  // Truefoundry & LLM Configuration
  const apiKey = process.env.TRUEFOUNDRY_API_KEY || process.env.OPENROUTER_API_KEY;
  const baseUrl = process.env.TRUEFOUNDRY_BASE_URL || process.env.A11YHAWK_BASE_URL;
  const modelName = process.env.A11YHAWK_MODEL ?? DEFAULT_MODEL;
  
  console.log(`a11yhawk scanning ${url} using model: ${modelName} ${baseUrl ? `at ${baseUrl}` : ''}...`);

  try {
    const scanOptions = {
      wcagVersion: '2.2',
      wcagLevel: 'AAA',
      annotatedScreenshot: true,
      onProgress: (e) => console.log(`  [${base}] [${e.stage}] ${e.message}`),
    };

    // Attach custom LLM configuration if credentials exist
    if (apiKey) {
      scanOptions.llm = {
        provider: 'openrouter', // Treats gateway as an OpenAI-compatible/OpenRouter provider
        apiKey,
        model: modelName,
      };
      
      // If a custom Truefoundry base URL is supplied, pass it through
      if (baseUrl) {
        scanOptions.llm.baseUrl = baseUrl;
      }
    }

    const report = await scan(url, scanOptions);

    // 1. Primary JSON report payload for systemic analyzer ingestion
    const payload = {
      tool: 'a11yhawk',
      url,
      scanned_at: new Date().toISOString(),
      result: report.structured,
      durationMs: report.durationMs,
      finalUrl: report.finalUrl,
      usage: report.usage ?? null, // Captures token cost/usage if AI ran
    };

    fs.writeFileSync(jsonPath, JSON.stringify(payload, null, 2), 'utf8');

    // 2. Optional auxiliary reports (HTML, Markdown, Screenshots)
    try {
      if (report.markdown) {
        fs.writeFileSync(path.join(reportsDir, `${base}.md`), report.markdown, 'utf8');
      }
      if (typeof renderHtmlReport === 'function' && report.structured) {
        fs.writeFileSync(path.join(reportsDir, `${base}.html`), renderHtmlReport(report), 'utf8');
      }
      if (report.screenshot) {
        fs.writeFileSync(path.join(reportsDir, `${base}.jpg`), report.screenshot);
      }
      if (report.annotatedScreenshot) {
        fs.writeFileSync(path.join(reportsDir, `${base}-annotated.jpg`), report.annotatedScreenshot);
      }
    } catch (artifactErr) {
      console.warn(`[${base}] Warning: Failed to save extra report artifacts:`, artifactErr.message);
    }

    console.log(
      `[${base}] Completed | Score: ${report.structured?.overallScore}/100 | Issues: ${report.structured?.issues?.length || 0}`
    );

    return null;
  } catch (error) {
    const errorMessage =
      error instanceof ScanError
        ? `Scan failed [${error.code}] retryable=${error.retryable}: ${error.message}`
        : error instanceof Error
          ? error.message
          : String(error);

    console.error(`Failed a11yhawk audit for ${url}: ${errorMessage}`);

    fs.writeFileSync(
      jsonPath,
      JSON.stringify(
        {
          analyzer_error: true,
          tool: 'a11yhawk',
          url,
          error: errorMessage,
          scanned_at: new Date().toISOString(),
        },
        null,
        2
      ),
      'utf8'
    );

    return {
      url,
      message: errorMessage,
    };
  }
}

async function main() {
  const jobDir = process.argv[2];
  if (!jobDir) {
    throw new Error('Usage: node run_a11yhawk.mjs <job_dir>');
  }

  const { urls: rawUrls, reportsDir } = ensureJob(jobDir, 'a11yhawk');
  const validUrls = await preflightCheck(rawUrls, reportsDir);

  if (validUrls.length === 0) {
    console.log('No valid URLs left to scan after pre-flight. Exiting.');
    return;
  }

  console.log(`a11yhawk starting batch scan for ${validUrls.length} URL(s)...`);

  const failures = [];
  const CONCURRENCY = 1;

  for (let i = 0; i < validUrls.length; i += CONCURRENCY) {
    const chunk = validUrls.slice(i, i + CONCURRENCY);
    const results = await Promise.all(
      chunk.map((url) => runOneUrl(url, reportsDir))
    );

    results.forEach((failure) => {
      if (failure) failures.push(failure);
    });
  }

  if (failures.length) {
    console.log(
      `a11yhawk completed with ${failures.length} failed URL(s). See error JSON files for details.`
    );
  } else {
    console.log('a11yhawk batch scan completed successfully.');
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});