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

# 5. Copy ONLY package.json (Skip the lockfile to force a clean Linux dependency tree)
COPY tools/package.json ./tools/

# 6. Install EVERYTHING in one single command so npm doesn't crash reading its own tree
RUN cd tools && \
    npm install --legacy-peer-deps html_codesniffer puppeteer && \
    npx -y playwright install chromium && \
    npx puppeteer browsers install chrome

# 7. Copy the rest of the application code
COPY . .

# 8. THE FAILSAFE: Symlink the module instead of running a nested npm install
RUN mkdir -p tools/tool_runners/html_sniffer_runner/node_modules && \
    ln -s /app/tools/node_modules/html_codesniffer /app/tools/tool_runners/html_sniffer_runner/node_modules/html_codesniffer