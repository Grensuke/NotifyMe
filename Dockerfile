FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build:web

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY code/ ./code/
COPY backend/ ./backend/
COPY dataset/ ./dataset/
COPY benchmarks/ ./benchmarks/
COPY --from=web /web/dist ./frontend/dist
RUN mkdir -p /app/.runtime && chown 10001:10001 /app/.runtime
USER 10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
