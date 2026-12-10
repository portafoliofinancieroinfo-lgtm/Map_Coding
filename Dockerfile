# syntax=docker/dockerfile:1

# Etapa 1: compilar la interfaz React
FROM node:22-slim AS ui-builder
WORKDIR /ui
COPY Ui/package.json Ui/package-lock.json ./
RUN npm ci
COPY Ui/ ./
RUN npm run build

# Etapa 2: runtime Python
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

ARG INSTALL_PLAYWRIGHT=1
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg git libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY Backend/requirements.txt ./Backend/requirements.txt
RUN pip install --no-cache-dir -r Backend/requirements.txt

RUN if [ "$INSTALL_PLAYWRIGHT" = "1" ]; then \
        playwright install --with-deps chromium \
        && rm -rf /var/lib/apt/lists/*; \
    fi

COPY Api/ ./Api/
COPY Backend/ ./Backend/
COPY Modulos/ ./Modulos/
COPY Plantillas/ ./Plantillas/
COPY Documentacion/ ./Documentacion/
COPY .env.example README.md ./
COPY --from=ui-builder /ui/dist ./Ui/dist

RUN useradd --create-home --uid 1000 mapstudio \
    && mkdir -p /app/Datos \
    && chown -R mapstudio:mapstudio /app/Datos \
    && if [ -d /opt/ms-playwright ]; then chmod -R a+rX /opt/ms-playwright; fi

USER mapstudio
VOLUME ["/app/Datos"]
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/salud', timeout=4)" || exit 1

CMD ["python", "-m", "uvicorn", "Api.servidor:app", "--host", "0.0.0.0", "--port", "8765"]
