FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd -r -u 10001 -s /usr/sbin/nologin appuser

COPY --chown=appuser:appuser main.py .

USER appuser

CMD ["python", "main.py"]
