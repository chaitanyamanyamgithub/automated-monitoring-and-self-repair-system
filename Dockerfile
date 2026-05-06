FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
COPY docker-requirements.txt .
COPY docker_vendor/ /vendor/
RUN if [ -d /vendor ] && [ "$(ls -A /vendor)" ]; then \
      cp -r /vendor/* /usr/local/lib/python3.11/site-packages/; \
    else \
      pip install --no-cache-dir -r docker-requirements.txt; \
    fi

COPY . .
