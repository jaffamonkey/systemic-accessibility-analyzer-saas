# 1. Start with a lightweight Python base image
FROM python:3.11-slim-bookworm

# 2. Install basic Linux utilities and Node.js (v20)
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    gnupg \
    libatomic1 \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 3. Install Playwright system dependencies globally
# (This ensures the OS has the graphics libraries, even as your tools use local browser binaries)
RUN npx -y playwright install-deps chromium

WORKDIR /app

# 4. Copy the Python requirements and install them
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the rest of your application code into the container
COPY . .

# 6. The Magic Loop: Walk through your tool runners and install their isolated Node environments
# (This looks for a package.json in every subfolder of tool_runners and installs it)
# Step 8: Your original, stable baseline loop
RUN for dir in tools/tool_runners/*/; do \
        if [ -f "$dir/package.json" ]; then \
            echo "Installing NPM dependencies for $dir..." && \
            cd "$dir" && \
            rm -rf node_modules && \
            npm install && \
            npm install --os=linux --cpu=x64 sharp && \
            npx -y playwright install chromium chromium-headless-shell && \
            cd /app; \
        fi; \
    done
