FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Patch OS packages that were fixed after the base image was built
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .

# Don't run as root
RUN useradd -r -u 1001 appuser && chown -R appuser /app
USER appuser

EXPOSE 8080
CMD ["gunicorn", "--chdir", "src", "-b", "0.0.0.0:8080", "thinknyx_devops_project:app"]