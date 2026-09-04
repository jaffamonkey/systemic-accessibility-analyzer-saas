# 1. Start with a lightweight Python base image
FROM python:3.11-slim-bookworm

# 2. Install basic Linux utilities and Node.js (v22)
RUN apt-get update && apt-get install -y \
    curl wget gnupg git \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 3. Force browsers to install inside the /app directory, NOT the /root/ directory
ENV PLAYWRIGHT_BROWSERS_PATH=/app/.cache/ms-playwright
ENV PUPPETEER_CACHE_DIR=/app/.cache/puppeteer

# 4. Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy your package files (You can safely restore your package-lock.json here!)
COPY tools/package.json tools/package-lock.json* ./tools/

# 6. Install NPM dependencies & Browsers globally
RUN cd tools && \
    npm install --legacy-peer-deps && \
    npx -y playwright install --with-deps && \
    npx puppeteer browsers install chrome

# 7. Copy the rest of the application
COPY . .

# 8. Create a non-root user, take ownership of the app, and switch to it
RUN useradd -m -s /bin/bash a11yuser && \
    chown -R a11yuser:a11yuser /app

# Switch to the non-root user! (This fixes the Chromium crashes)
USER a11yuser