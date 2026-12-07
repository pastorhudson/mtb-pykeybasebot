FROM python:3.14-slim
#Install Deno for yt-dlp
COPY --from=denoland/deno:bin-2.5.6 /deno /usr/local/bin/deno
# Install system dependencies including ffmpeg, PostgreSQL client library, and gosu
RUN apt-get update && apt-get install -y \
    wget \
    curl \
    gnupg \
    ca-certificates \
    ffmpeg \
    libpq-dev \
    gosu \
    && rm -rf /var/lib/apt/lists/*

# Install Keybase
RUN mkdir -p /usr/local/bin && \
    cd /tmp && \
    curl -sS --remote-name https://prerelease.keybase.io/keybase_amd64.deb && \
    dpkg-deb --fsys-tarfile keybase_amd64.deb | tar -xvf - --strip-components=3 ./usr/bin/keybase && \
    mv keybase /usr/local/bin/ && \
    chmod +x /usr/local/bin/keybase && \
    rm -f keybase_amd64.deb && \
    echo "-----> Keybase installed successfully" && \
    echo "-----> Keybase version:" && \
    keybase -v

# Add Keybase to PATH explicitly
ENV PATH="/usr/local/bin:${PATH}"

# Create a non-root user to run the app
RUN useradd -m -u 1000 appuser && \
    mkdir -p /app && \
    chown -R appuser:appuser /app

ENV HOME=/app
WORKDIR /app

# Copy dependency files first (for layer caching)
COPY pyproject.toml uv.lock ./

# Install uv and Python dependencies
RUN pip install --no-cache-dir uv && \
    uv sync --frozen

#Install Camoufox
ENV CAMOUFOX_CACHE_DIR=/app/.camoufox

RUN uv run python -m camoufox fetch && \
    chown -R appuser:appuser /app/.cache/camoufox && \
    chmod -R 755 /app/.cache/camoufox && \
    CAMOUFOX_PACKAGE="$(uv run python -c 'import camoufox; from pathlib import Path; print(Path(camoufox.__file__).parent)')" && \
    find "$CAMOUFOX_PACKAGE" -type d -exec chmod 755 {} \; && \
    find "$CAMOUFOX_PACKAGE" -type f -exec chmod 644 {} \; && \
    rm -rf "$CAMOUFOX_PACKAGE/__pycache__"

# Verify ffmpeg is available
RUN ffmpeg -version

# Copy application code and set ownership
COPY --chown=appuser:appuser . .

# Copy and set up entrypoint
COPY entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/entrypoint.sh

# Create storage directory (will be overridden by Dokku mount, but good for local dev)
RUN mkdir -p /app/storage && \
    chown -R appuser:appuser /app/storage

# Stay as root for entrypoint to fix permissions
# USER appuser  # Remove this line

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["bash"]