FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DB_PATH=/data/talevyr.db TALEVYR_CREDENTIALS_FILE=/data/credentials.json \
    HOME=/data LANGSUITE_ALLOW_UNSANDBOXED_CUSTOM_CODE=0 LANGSUITE_ALLOW_HOST_MUTATION=0
WORKDIR /app
COPY deploy/server/requirements-server.txt /app/requirements-server.txt
RUN pip install --no-cache-dir -r requirements-server.txt \
    && groupadd --gid 10001 talevyr && useradd --uid 10001 --gid 10001 --no-create-home talevyr
COPY --chown=10001:10001 . /app/
RUN mkdir -p /data /restore-work /app/branch_demo_content/user_library \
    && chown -R 10001:10001 /data /restore-work /app/branch_demo_content/user_library
USER 10001:10001
CMD ["python", "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000", "--workers", "1", "--no-proxy-headers", "--no-access-log", "--timeout-graceful-shutdown", "90"]
