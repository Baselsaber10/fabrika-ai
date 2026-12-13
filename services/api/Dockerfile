# syntax=docker/dockerfile:1
# Fabrika AI API. Built by Hugging Face Spaces (Docker SDK) and by CI.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Hugging Face Spaces run containers as user 1000.
RUN useradd --create-home --uid 1000 app
WORKDIR /home/app/api

COPY requirements.lock ./
RUN pip install -r requirements.lock huggingface-hub==2.7.0

COPY pyproject.toml ./
COPY app ./app
COPY core ./core
COPY config ./config
RUN pip install --no-deps .

# The model lives in a private Hugging Face model repo. The token is a build
# secret: it is never written to a layer. Without it (CI), the image is built
# without the model and only the imports are checked.
ARG MODEL_REPO=baselsaber01/fabrika-damage-v1
ARG MODEL_REVISION=main
RUN --mount=type=secret,id=HF_TOKEN,mode=0444,required=false \
    if [ -f /run/secrets/HF_TOKEN ]; then \
      python -c "from huggingface_hub import hf_hub_download; hf_hub_download('${MODEL_REPO}', 'damage-v1.onnx', revision='${MODEL_REVISION}', token=open('/run/secrets/HF_TOKEN').read().strip(), local_dir='models')"; \
    else \
      echo "No HF_TOKEN build secret: building without the model"; \
    fi \
 && chown -R app:app /home/app/api

USER app
ENV FABRIKA_MODEL_PATH=/home/app/api/models/damage-v1.onnx \
    FABRIKA_DOCS=false \
    FABRIKA_THREADS=2
EXPOSE 7860
CMD ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers", "--no-server-header"]
