FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home app \
    && mkdir /app-data \
    && chown app:app /app-data
ENV KISAN_DB_PATH=/app-data/accounts.sqlite3
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]

FROM base AS ai
ADD --checksum=sha256:ab5837cca2317cfb7ecb5f85b550934e7355cd9df74cdde6e106581457034dbb https://github.com/ggml-org/llama.cpp/releases/download/b12774/llama-b12774-bin-ubuntu-x64.tar.gz /tmp/llama.tar.gz
COPY requirements-ai.txt .
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 libatomic1 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /opt/llama /model-cache \
    && tar -xzf /tmp/llama.tar.gz -C /opt/llama --strip-components=1 \
    && rm /tmp/llama.tar.gz \
    && chown app:app /model-cache \
    && pip install --no-cache-dir -r requirements-ai.txt
ENV KISAN_MODE=ai KISAN_LLAMA_SERVER=/opt/llama/llama-server KISAN_MODEL_CACHE=/model-cache \
    LD_LIBRARY_PATH=/opt/llama HF_HOME=/model-cache HF_HUB_DISABLE_XET=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
RUN /opt/llama/llama-server --version
COPY app ./app
USER app

FROM base AS default
COPY app ./app
USER app
