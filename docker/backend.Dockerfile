FROM python:3.12-slim

WORKDIR /app
ENV PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

ENV PIP_DEFAULT_TIMEOUT=120 PIP_RETRIES=10

# CPU-only torch: the default Linux wheel pulls several GB of NVIDIA CUDA libs this image never uses
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY pyproject.toml README.md ./
COPY backend ./backend
COPY data ./data
# Cache mount keeps downloaded wheels across failed builds, so a retry resumes instead of starting over
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -e .

EXPOSE 8002
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8002"]

