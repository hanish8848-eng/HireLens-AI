FROM node:22-alpine AS frontend
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HIRELENS_STATIC=/app/static HIRELENS_DB=/app/data/history.sqlite3
COPY backend/requirements.txt backend/requirements-semantic.txt ./
ARG INSTALL_SEMANTIC=0
RUN if [ "$INSTALL_SEMANTIC" = "1" ]; then pip install --no-cache-dir -r requirements-semantic.txt; else pip install --no-cache-dir -r requirements.txt; fi
COPY backend/app ./app
COPY --from=frontend /ui/dist ./static
RUN useradd -m -u 10001 hirelens && mkdir -p /app/data && chown -R hirelens:hirelens /app
USER hirelens
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
