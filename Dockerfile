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

# 4. Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the FULL application source code FIRST
COPY . .

# 6. SCORCHED EARTH (edgesOut Fix): Delete any local Mac/Windows modules that copied over
RUN rm -rf tools/node_modules \
    tools/package-lock.json \
    tools/tool_runners/html_sniffer_runner/node_modules \
    tools/tool_runners/html_sniffer_runner/package-lock.json

# 7. NESTED FIRST (edgesOut Fix): Install the nested folder before the parent
RUN cd tools/tool_runners/html_sniffer_runner && \
    npm cache clean --force && \
    npm install --no-package-lock

# 8. Install the parent folder SECOND
RUN cd tools && npm install --legacy-peer-deps

# 9. Force Playwright and Puppeteer to download their respective browsers
RUN cd tools && \
    npx playwright install chromium && \
    npx puppeteer browsers install chrome