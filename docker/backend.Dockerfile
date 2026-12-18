# syntax=docker/dockerfile:1

# ---- build: resolve dependencies into a self-contained virtualenv ----
FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_DEFAULT_TIMEOUT=120 PIP_RETRIES=10 \
    FASTEMBED_CACHE_PATH=/opt/models
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH

WORKDIR /src
COPY pyproject.toml README.md ./
COPY backend ./backend
# Non-editable install: the app code lands in the venv, so the runtime stage needs nothing else from /src.
RUN --mount=type=cache,target=/root/.cache/pip pip install . && pip uninstall -y pip

# Bake the embedding model into the image: containers start offline and without a first-request delay.
ARG EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('${EMBEDDING_MODEL}')"

# ---- runtime: venv + model + config, nothing else ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH \
    FASTEMBED_CACHE_PATH=/opt/models

RUN useradd --create-home --uid 1000 app
WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder --chown=app:app /opt/models /opt/models
COPY --chown=app:app config ./config
COPY --chown=app:app data/sample_docs ./data/sample_docs
RUN mkdir -p logs data && chown app:app logs data

USER app
EXPOSE 8002
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8002"]
