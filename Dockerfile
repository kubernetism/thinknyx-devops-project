# syntax=docker/dockerfile:1

# ---------- base: OS patches + runtime dependencies ----------
FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Patch OS packages that were fixed after the base image was built
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# setuptools<81 keeps pkg_resources, which gunicorn still imports
RUN pip install --no-cache-dir --upgrade pip wheel "setuptools<81" \
    && pip install --no-cache-dir -r requirements.txt gunicorn

# ---------- test: the build stops here if any test fails ----------
FROM base AS test

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
RUN python -m pytest -q && touch /app/.tests-passed

# ---------- final: runtime image, only built if tests passed ----------
FROM base AS final

# Only the app is copied: no tests, no pytest, no dev files
COPY src ./src

# Makes this stage depend on the test stage without copying anything into the image
RUN --mount=type=bind,from=test,source=/app/.tests-passed,target=/tmp/.tests-passed true

# CI passes the commit SHA, so the UI can show which build each pod runs
ARG GIT_SHA=dev
ENV GIT_SHA=$GIT_SHA

# Don't run as root
RUN useradd -r -u 1001 appuser && chown -R appuser /app
USER appuser

EXPOSE 8080
CMD ["gunicorn", "--chdir", "src", "-b", "0.0.0.0:8080", "thinknyx_devops_project:app"]