FROM python:3.12-slim

# Set working directory
WORKDIR /app

# curl is for the health check. No compiler: every package in uv.lock has a wheel.
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for faster package management
RUN pip install --no-cache-dir uv

# Create the non-root user before the install, so the virtualenv is written once
# with the right owner. A recursive chown afterwards stored all of it a second time.
RUN useradd --create-home --shell /bin/bash appuser && chown appuser:appuser /app
USER appuser

# Copy dependency files
COPY --chown=appuser:appuser pyproject.toml uv.lock README.md ./

# Install Python dependencies
RUN uv sync --frozen --no-cache

# Copy application code and scripts
COPY --chown=appuser:appuser src/ ./src/
COPY --chown=appuser:appuser scripts/ ./scripts/

# Make scripts executable
RUN chmod +x scripts/*.sh

# Health check for ECS
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

# Expose port for FastAPI (matching your script's port 8001)
EXPOSE 8001

# Default command - will be overridden in ECS task definitions
CMD ["python", "--version"]
