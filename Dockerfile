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

# 5. Copy ONLY the main Node config first (Restoring your working cache order)
COPY tools/package.json tools/package-lock.json* ./tools/

# 6. Install main dependencies and FORCE browsers to download
# (I removed your PUPPETEER_SKIP_DOWNLOAD line here so Chrome actually installs)
RUN cd tools && \
    npm install --legacy-peer-deps && \
    npx -y playwright install chromium && \
    npx puppeteer browsers install chrome

# 7. Copy the rest of the application code
COPY . .

# 8. Fix the HTML Sniffer missing script WITHOUT triggering the npm bug
# We explicitly install exactly what it needs, ignoring package.json completely
RUN cd tools/tool_runners/html_sniffer_runner && \
    rm -rf node_modules package-lock.json && \
    npm install html_codesniffer puppeteer --no-save