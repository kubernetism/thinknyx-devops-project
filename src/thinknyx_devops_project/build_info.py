"""Facts about the running build, shown in the UI and served at /api/version.

GIT_SHA is baked into the image by CI (docker build --build-arg GIT_SHA=...).
Everything else comes from the container environment, so a pod can report
exactly which build it runs and where.
"""
import os
import socket
import sys
import time
from datetime import datetime, timezone

STARTED = time.time()
DEFAULT_IMAGE_REPO = "safdaralishah/thinknyx-flask"


def get_build_info(environ=None, now=None):
    env = os.environ if environ is None else environ
    now = time.time() if now is None else now
    sha = (env.get("GIT_SHA") or "").strip() or "dev"
    image_repo = env.get("IMAGE_REPO") or DEFAULT_IMAGE_REPO
    return {
        "sha": sha,
        "short_sha": sha[:7],
        "image": f"{image_repo}:{sha}",
        "pod": env.get("HOSTNAME") or socket.gethostname(),
        "namespace": env.get("POD_NAMESPACE", ""),
        "node": env.get("NODE_NAME", ""),
        "environment": env.get("APP_ENV", "local"),
        "github_repo": env.get("GITHUB_REPO", ""),
        "started_at": datetime.fromtimestamp(STARTED, timezone.utc).isoformat(timespec="seconds"),
        "uptime_seconds": int(now - STARTED),
        "python": sys.version.split()[0],
    }