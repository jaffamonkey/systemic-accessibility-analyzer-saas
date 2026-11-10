import fs from 'node:fs';
import path from 'node:path';
import { DEFAULT_MODEL, renderHtmlReport, scan, ScanError } from 'a11yhawk';

// Import shared utilities from your CommonJS utils file
import utils from '../common/job_utils.cjs';
const { safeSlug, ensureJob, preflightCheck } = utils;

async function runOneUrl(url, reportsDir) {
  const base = safeSlug(url);
  const jsonPath = path.join(reportsDir, `${base}.json`);

  const apiKey = process.env.GEMINI_API_KEY || process.env.A11YHAWK_API_KEY;
  // Use exact clean model identifier accepted by Google AI Studio
  const modelName = process.env.A11YHAWK_MODEL || 'gemini-2.5-flash';

  console.log(`a11yhawk scanning ${url} using Gemini model: ${modelName}...`);

  try {
    const scanOptions = {
      mode: 'full',
      wcagVersion: '2.2',
      wcagLevel: 'AAA',
      annotatedScreenshot: false, // Must be false for Google AI Studio's OpenAI shim
      onProgress: (e) => console.log(`  [${base}] [${e.stage}] ${e.message}`),
    };

    if (apiKey) {
      scanOptions.llm = {
        provider: 'openrouter',
        apiKey,
        baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai/',
        model: 'gemini-2.5-flash',
      };
    } else {
      console.warn(`[${base}] Warning: No API key found. Defaulting to Lighthouse.`);
    }

    const report = await scan(url, scanOptions);

    const payload = {
      tool: 'a11yhawk',
      url,
      scanned_at: new Date().toISOString(),
      result: report.structured,
      durationMs: report.durationMs,
      finalUrl: report.finalUrl,
      usage: report.usage ?? null,
    };

    fs.writeFileSync(jsonPath, JSON.stringify(payload, null, 2), 'utf8');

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