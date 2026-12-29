FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/cache/huggingface \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# CPU-only PyTorch wheels: no CUDA or NVIDIA GPU required in this container.
RUN pip install --no-cache-dir torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
COPY requirements-demo.txt /app/requirements-demo.txt
RUN pip install --no-cache-dir -r requirements-demo.txt

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /cache/huggingface \
    && chown -R appuser:appuser /cache /app

COPY --chown=appuser:appuser app /app/app
COPY --chown=appuser:appuser tests /app/tests
COPY --chown=appuser:appuser scripts /app/scripts

USER appuser
EXPOSE 8000
CMD ["python", "-m", "app.start_api"]
