FROM python:3.12-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY src /app/src
COPY adapters/telegram /app/adapters/telegram
RUN pip install --no-cache-dir -r /app/adapters/telegram/requirements.txt

COPY adapters/telegram/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENV PYTHONPATH=/app/src:/app/adapters/telegram/src
ENV PYTHONUNBUFFERED=1
ENV WORK_OS_VAULT=/vault

CMD ["./entrypoint.sh"]
