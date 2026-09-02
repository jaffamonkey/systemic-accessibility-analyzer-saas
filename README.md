# 🛠 Local Development Setup: Systemic Accessibility Analyzer

This guide covers running the Systemic Accessibility Analyzer pipeline locally. The architecture requires Python (FastAPI & Celery), Node.js (Analysis engines & Playwright), and Redis (Task broker).

---

## 🧠 How It Works Locally (The API, Redis, & Celery)

Because accessibility scans take several minutes to run, they cannot be handled directly by the web server (FastAPI), or the website would freeze while waiting for the tools to finish. 

Here is how the architecture solves this locally:
1. **The Web Server (FastAPI):** When you click "Start Audit", FastAPI catches the request. Instead of running the scan, it drops a "Job Ticket" into a queue.
2. **The Message Broker (Redis):** Redis acts as the waiting room. It holds onto the Job Ticket and manages the queue of pending audits.
3. **The Background Worker (Celery):** Celery constantly watches the Redis waiting room. As soon as it sees a ticket, it picks it up, runs the heavy Node.js scanners in the background, and uploads the final dashboard to Supabase.

---

## Prerequisites

*   **Python 3.11+**
*   **Node.js 18+**
*   **Redis** (Used by Celery for task management)
*   **Git**

## 1. Install System Dependencies & Redis

Since the worker needs a message broker to queue the audits, you will need Redis running locally. On macOS, the easiest way is via Homebrew:

```bash
# Install and start Redis as a background service
brew install redis
brew services start redis

# (Optional) Verify it is running. It should reply with "PONG"
redis-cli ping
```

## 2. Python Environment Setup (API & Celery)

Set up a virtual environment to keep your Python dependencies isolated, then install the required packages.

```bash
# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

## 3. Node.js Environment Setup (Analysis Engines)

The underlying scanners (Oobee, Pa11y, Axe, and the Playwright visual tools) require Node modules and local browser binaries.

```bash
# Navigate to your tools directory (adjust if your package.json is in a subfolder)
npm install

# Install Playwright browser binaries (Required for tab-map and contrast-checker)
npx playwright install chromium
```

## 4. Environment Variables

Create a `.env` file in the root of your project. You will need your Supabase credentials so the local worker can upload the generated dashboards and Excel files.

```ini
# .env
SUPABASE_URL=[https://egkooimzwjfgetyewgsy.supabase.co](https://egkooimzwjfgetyewgsy.supabase.co)
SUPABASE_KEY=your_supabase_service_role_key

# Local Redis Broker URL
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

## 5. Booting the Stack

To run the full system locally, you need two terminal windows running side-by-side: one for the web server and one for the background worker.

**Terminal 1: Start the FastAPI Server**
This serves the API endpoints and your frontend HTML pages.
```bash
# Ensure your virtual environment is active
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

**Terminal 2: Start the Celery Worker**
This listens to Redis for jobs and executes the actual Node.js scripts.
```bash
# Ensure your virtual environment is active
source venv/bin/activate
celery -A accessibility_tasks worker --loglevel=info --concurrency=4
```

## 6. Triggering a Local Audit

Once everything is running, navigate to `http://localhost:8000` (or whichever port you've configured for the frontend) in your browser. 

Because you are running locally, the frontend JavaScript will automatically point to your local FastAPI endpoints instead of Railway. You can fill out the form, click **Start Audit**, and watch the logs process the job in real-time in Terminal 2!

---

## Troubleshooting

*   **Celery isn't picking up tasks:** Ensure Redis is running (`redis-cli ping`). Check that `CELERY_BROKER_URL` in your `.env` is pointing to `localhost:6379`.
*   **Playwright / Screenreader crashing:** Ensure you ran `npx playwright install` so the headless browser is available to the tools.
*   **Supabase 403/404 errors:** Double-check that your `.env` file contains the correct API keys and that they match the project environment you are testing against.