FROM node:24-alpine AS ui
WORKDIR /console
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/public ./public
COPY frontend/src ./src
RUN npm run build

FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 STATIC_DIR=/srv/static
WORKDIR /srv
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd -r -u 10001 pulse
COPY backend/app ./app
USER pulse
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-proxy-headers"]

# Optional low-memory build reuses a previously compiled, tested console.
FROM runtime AS local
COPY frontend/dist ./static

FROM runtime AS standard
COPY --from=ui /console/dist ./static
