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

# 5. Copy Node config (Cached unless tools/package.json changes)
COPY tools/package.json tools/package-lock.json* ./tools/

# 6. Bypass Puppeteer's duplicate browser download
ENV PUPPETEER_SKIP_DOWNLOAD=true

# 7. Install NPM dependencies and the Chromium binary ONCE for the whole suite
RUN cd tools && \
    npm install --legacy-peer-deps && \
    npx -y playwright install chromium

# 8. Copy the full application source code last
COPY . .