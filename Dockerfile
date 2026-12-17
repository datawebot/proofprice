# ProofPrice -- the cached demo, for Cloud Run.
#
#   docker build -t proofprice .
#   docker run --rm -p 8080:8080 -e PORT=8080 proofprice
#
# No datawebot key goes into this image or the service: the app serves prices
# from proofprice/data/prices.json and never fetches.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PROOFPRICE_PUBLIC=1 \
    PORT=8080

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

RUN useradd --create-home --uid 10001 app
COPY --chown=root:root . .
# Real title, description and crawlable text in Streamlit's HTML shell.
RUN python tools/seo_shell.py && python tools/seo_shell.py --check
USER app

EXPOSE 8080

# sh -c so $PORT expands (Cloud Run sets PORT=8080); exec so streamlit
# replaces the shell as PID 1 and receives SIGTERM directly.
CMD ["sh", "-c", "exec python -m streamlit run proofprice/app.py --server.port=\"${PORT:-8080}\" --server.address=0.0.0.0 --server.headless=true --server.fileWatcherType=none --browser.gatherUsageStats=false --client.toolbarMode=viewer"]
