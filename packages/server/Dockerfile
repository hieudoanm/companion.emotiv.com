# Emotiv Companion Hub — self-hosted team server.
# Zero runtime dependencies beyond the Python standard library.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    HUB_DATA_DIR=/data \
    HUB_PORT=8770

WORKDIR /app
COPY openemotiv_hub ./openemotiv_hub

# Run as an unprivileged user; the data volume must be writable by it.
RUN useradd --create-home hub && mkdir -p /data && chown hub:hub /data
USER hub

EXPOSE 8770
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8770/health', timeout=2)"

CMD ["python", "-m", "openemotiv_hub.server"]
