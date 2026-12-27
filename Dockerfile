FROM node:24-bookworm-slim AS frontend-build
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 \
    API_BASE_URL=http://127.0.0.1:8002 MCP_BASE_URL=http://127.0.0.1:8001/mcp \
    NO_PROXY=localhost,127.0.0.1,::1 PORT=10000
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends nginx curl tini \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY backend/ backend/
COPY mcp_server/ mcp_server/
COPY data/dataset/twiggy_genie_v1/ data/dataset/twiggy_genie_v1/
COPY deployment/ deployment/
COPY --from=frontend-build /src/frontend/dist/ /usr/share/nginx/html/
# Windows Git may create CRLF in shell scripts. Normalize during build.
RUN sed -i 's/\r$//' deployment/start.sh deployment/nginx.conf
EXPOSE 10000
ENTRYPOINT ["/usr/bin/tini","--"]
CMD ["bash", "deployment/start.sh"]
