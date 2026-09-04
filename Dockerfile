# 1. Start with a lightweight Python base image
FROM python:3.11-slim-bookworm

# 2. Install basic Linux utilities and Node.js (v22)
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 3. Install Playwright system dependencies globally
RUN npx -y playwright install-deps chromium

WORKDIR /app

# 4. Copy and install Python dependencies (Cached unless requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the FULL application source code FIRST
# This ensures that any nested package.json files and local file dependencies are present.
COPY . .

# 6. Install NPM dependencies for the main tools folder
RUN cd tools && npm install --legacy-peer-deps

# 7. Install nested dependencies for HTML Sniffer (Safeguard against npm edgesOut bug)
RUN cd tools/tool_runners/html_sniffer_runner && \
    rm -rf node_modules package-lock.json && \
    npm install --no-package-lock

# 8. Force Playwright and Puppeteer to download their respective browsers
RUN cd tools && \
    npx playwright install chromium && \
    npx puppeteer browsers install chrome