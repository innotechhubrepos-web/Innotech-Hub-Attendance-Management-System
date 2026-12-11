# ── Build stage ────────────────────────────────────────────────────────
FROM node:22-alpine AS build

WORKDIR /app

# Copy manifests first so `npm ci` is cached until dependencies actually change.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# The API origin is baked into the bundle at build time (Vite inlines VITE_*),
# so it must be supplied here, not at container start. The build fails fast if
# this is missing, localhost, or non-https — see assertProductionEnv in
# vite.config.ts.
ARG VITE_API_BASE_URL
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

# Type-check, lint, and test before producing an artifact: a container that
# builds from broken source is worse than a failed build.
RUN npm run typecheck && npm run lint && npm run test
RUN npm run build

# ── Runtime stage ──────────────────────────────────────────────────────
FROM nginx:1.27-alpine AS runtime

# Only the built static assets ship — no node_modules, no source, no toolchain.
COPY --from=build /app/dist /usr/share/nginx/html
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf

# Substitute the real API origin into the CSP header at image build time.
ARG VITE_API_BASE_URL
RUN sed -i "s|API_ORIGIN|${VITE_API_BASE_URL}|g" /etc/nginx/conf.d/default.conf

# Run unprivileged: the stock nginx image's non-root user already owns the
# cache/run dirs it needs, and port 8080 avoids requiring CAP_NET_BIND_SERVICE.
USER nginx

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
