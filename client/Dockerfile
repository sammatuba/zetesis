# Use the official Node.js 24 slim image as the base image
FROM node:24-slim as base


# Set the working directory inside the container
WORKDIR /app

# posthog-cli loads CA certs from the system store, which node:slim doesn't ship
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*


# Build-time public config. Defaults are the hosted service's values so an
# argument-less build is unchanged; a self-hosted build passes its own with
# --build-arg (NEXT_PUBLIC_* is inlined by `next build`, so it must be here).
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ARG NEXT_PUBLIC_POSTHOG_KEY=
ARG NEXT_PUBLIC_POSTHOG_HOST=
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_POSTHOG_KEY=$NEXT_PUBLIC_POSTHOG_KEY
ENV NEXT_PUBLIC_POSTHOG_HOST=$NEXT_PUBLIC_POSTHOG_HOST


# Copy package.json and yarn.lock to the working directory
# This is done separately to leverage Docker cache.
# If these files haven't changed, Docker will use the cached layer for yarn install.
COPY package.json yarn.lock ./


# Install dependencies using yarn and posthog-cli for source map uploads.
# Only runs again when package.json or yarn.lock changes. The cache mount keeps
# the downloaded packages between builds on the same machine and out of the image.
RUN --mount=type=cache,target=/usr/local/share/.cache/yarn \
    yarn install --frozen-lockfile && \
    yarn global add @posthog/cli

# Add yarn global bin to PATH
ENV PATH="/root/.yarn/bin:$PATH"


# Copy the rest of the application code to the working directory
# This layer will only be rebuilt if the application code changes.
# Ensure .dockerignore is properly configured to exclude unnecessary files.
COPY . .


# Build the Next.js application
# This will only run if the code (above) or dependencies (further above) changed.
# NEXT_OUTPUT: see next.config.ts. The cache mount is Next's own compiler cache.
RUN --mount=type=cache,target=/app/.next/cache \
    --mount=type=secret,id=POSTHOG_ENV_ID \
    --mount=type=secret,id=POSTHOG_CLI_TOKEN \
    set -eu; \
    if [ -s /run/secrets/POSTHOG_ENV_ID ] && [ -s /run/secrets/POSTHOG_CLI_TOKEN ]; then \
      export PRIVATE_SOURCEMAPS=1; \
    fi; \
    NEXT_OUTPUT=standalone yarn build; \
    if [ "${PRIVATE_SOURCEMAPS:-0}" = 1 ]; then \
      POSTHOG_CLI_ENV_ID="$(cat /run/secrets/POSTHOG_ENV_ID)"; \
      POSTHOG_CLI_TOKEN="$(cat /run/secrets/POSTHOG_CLI_TOKEN)"; \
      export POSTHOG_CLI_ENV_ID POSTHOG_CLI_TOKEN; \
      posthog-cli sourcemap inject --directory .next; \
      posthog-cli sourcemap upload --directory .next; \
    else \
      echo "No PostHog secrets: skipping source map upload"; \
    fi; \
    find .next -name '*.map' -delete


# Use the official Node.js 24 slim image for running the app
FROM node:24-slim as production


# Set the working directory
WORKDIR /app


# Set production environment variables
ENV NODE_ENV=production
# ARGs do not cross stages; redeclare so the runtime sees the same values
# the bundle was built with.
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ARG NEXT_PUBLIC_POSTHOG_KEY=
ARG NEXT_PUBLIC_POSTHOG_HOST=
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_POSTHOG_KEY=$NEXT_PUBLIC_POSTHOG_KEY
ENV NEXT_PUBLIC_POSTHOG_HOST=$NEXT_PUBLIC_POSTHOG_HOST


# The standalone server listens on HOSTNAME, and Docker sets that to the container
# id. Caddy reaches the client at localhost:3000 (deploy/caddy/Caddyfile).
ENV HOSTNAME=0.0.0.0
ENV PORT=3000


# The server with only the packages it uses. Next leaves static files and public/
# out of the standalone folder, so they are copied beside it. Do not install the
# packages here again: that layer was 1.8 GB and most of the build and push time.
COPY --from=base /app/.next/standalone ./
COPY --from=base /app/.next/static ./.next/static
COPY --from=base /app/public ./public


# Without its native part, sharp is missing silently and images are served at full size.
RUN node -e "require('sharp')"


# Expose port 3000 to the outside world
EXPOSE 3000


# Define the command to start the Next.js application
CMD ["node", "server.js"]
