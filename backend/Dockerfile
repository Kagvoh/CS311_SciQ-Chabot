FROM python:3.11-slim

ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu
ARG PRELOAD_MODELS=1

ENV HF_HOME=/app/.cache/huggingface \
    PORT=8000 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install torch --index-url ${TORCH_INDEX_URL} \
    && pip install -r requirements.txt

COPY . .

RUN if [ "${PRELOAD_MODELS}" = "1" ]; then python scripts/download_models.py; fi

EXPOSE 8000

# Chỉ chạy 1 worker vì các mô hình Embedding + Reranker + NLI chiếm nhiều RAM
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --workers 1"]
