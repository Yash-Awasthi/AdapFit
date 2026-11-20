# AdapFit backend. Build from the repository root: docker build -t adapfit .
# Base images are pinned by digest: a tag can be re-pointed, a digest cannot.
# Refreshed deliberately (Renovate raises the PR), not by a rebuild.
FROM python:3.14-slim@sha256:22eafb370920ad8b429e0aec3fff433e0669968519f5d60469d83729c138b28b
COPY --from=ghcr.io/astral-sh/uv:0.13.0@sha256:cdc6093146eb3ff6a40107b38f008b789e050e77ad87865e381d9917da55a168 /uv /bin/uv

# MediaPipe's native library links EGL and GLES at import time, even on CPU.
# upgrade first so the base image's OS packages carry the latest security fixes.
RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends libegl1 libgles2 \
    && rm -rf /var/lib/apt/lists/*
# uv installs the app; the base image's pip only adds its vendored packages to the scan.
RUN python -m pip uninstall -y pip

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /app/backend
# `src` is installed as a path dependency, so the root project and the source
# land before the sync; the API no longer patches sys.path (plan m3.2.1).
COPY pyproject.toml /app/pyproject.toml
COPY src/ /app/src/
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-cache

COPY backend/ /app/backend/
ADD https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task     ./app/data/pose_landmarker_full.task
RUN useradd -m -u 1000 app && chown -R app:app /app/backend/app/data
USER app

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=8000
# Only the platform proxy reaches the container, so X-Forwarded-For is the client address.
ENV FORWARDED_ALLOW_IPS="*"
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/health')"

# Workers share state through the database (app/core/durable.py, app/core/accounts.py).
CMD ["sh", "-c", "if [ -n \"$DATABASE_URL\" ]; then python -m scripts.apply_migrations && python -m scripts.migrate_feature_state_json || exit 1; fi; exec uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers ${WEB_CONCURRENCY:-2} --proxy-headers"]
