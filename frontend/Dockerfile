# ── Stage 1: Build ────────────────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app
COPY package*.json ./
# npm ci installs exactly what package-lock.json lists, so builds are repeatable
RUN npm ci
COPY . .

ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL
# Set to false to hide the demo accounts on the sign-in page
ARG VITE_SHOW_DEMO_LOGINS=true
ENV VITE_SHOW_DEMO_LOGINS=$VITE_SHOW_DEMO_LOGINS

RUN npm run build

# ── Stage 2: Serve with Nginx ─────────────────────────────────────────────────
FROM nginx:alpine

# Copy built files
COPY --from=builder /app/dist /usr/share/nginx/html

# Nginx config — handles SPA routing + proxies /api to backend
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget -q --spider http://localhost/health || exit 1   # nginx:alpine has busybox wget, not curl

CMD ["nginx", "-g", "daemon off;"]
