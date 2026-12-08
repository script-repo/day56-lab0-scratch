FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY data/ data/
ARG APP_VERSION=dev
ARG APP_BUILD_NUMBER
ARG APP_BUILD_ATTEMPT=1
ENV APP_VERSION=${APP_VERSION} APP_BUILD_NUMBER=${APP_BUILD_NUMBER} APP_BUILD_ATTEMPT=${APP_BUILD_ATTEMPT} DB_PATH=/data/ask-the-archive.db
RUN mkdir -p /data && chown 10001:10001 /data
USER 10001
EXPOSE 8000
CMD ["python", "-m", "app.main"]
