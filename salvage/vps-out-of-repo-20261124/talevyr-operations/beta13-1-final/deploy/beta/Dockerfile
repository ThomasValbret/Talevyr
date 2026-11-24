FROM python:3.14.4-slim@sha256:2ca02f32b4d9d893863367ce07ec1972819f476dd38d8612f2a9cb6a41cbb727
WORKDIR /app
COPY deploy/beta/requirements.lock /requirements.lock
RUN pip install --no-cache-dir -r /requirements.lock
COPY . /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
CMD ["python","-m","uvicorn","beta.engine_app:app","--uds","/run/talevyr/engine.sock","--no-access-log","--workers","1","--no-proxy-headers"]
