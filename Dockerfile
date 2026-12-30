FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data BACKUP_DIR=/backups TZ=Europe/Madrid HOME=/data
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -r -u 10001 hogar
COPY backend ./backend
COPY frontend ./frontend
COPY scripts ./scripts
RUN mkdir -p /data /backups && chown -R hogar:hogar /data /backups /app
USER hogar
EXPOSE 8080
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8080","--proxy-headers","--forwarded-allow-ips","127.0.0.1"]
