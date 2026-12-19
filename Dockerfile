FROM python:3.12-slim

# git is needed to install docqa straight from GitHub.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir ".[embed,claude,pdf]"

RUN useradd --create-home bot && mkdir -p /data && chown bot /data
USER bot

ENV DOCQA_INDEX=/data/index \
    DOCQA_DOCS_DIR=/data/documents \
    PYTHONUNBUFFERED=1
VOLUME ["/data"]

CMD ["docqa-bot"]
