import socket

import pytest

from thinknyx_devops_project import app
from thinknyx_devops_project.build_info import STARTED, get_build_info

SHA = "b38d9eda302ccd58c0515945c214d8c451b62893"


def test_defaults_when_nothing_is_set():
    info = get_build_info({})
    assert info["sha"] == "dev"
    assert info["short_sha"] == "dev"
    assert info["image"] == "safdaralishah/thinknyx-flask:dev"
    assert info["environment"] == "local"
    assert info["namespace"] == "" and info["node"] == "" and info["github_repo"] == ""
    assert info["pod"] == socket.gethostname()


def test_values_come_from_the_environment():
    info = get_build_info({
        "GIT_SHA": SHA, "HOSTNAME": "prod-deploy-abc12", "POD_NAMESPACE": "prod-ns",
        "NODE_NAME": "worker-1", "APP_ENV": "production", "GITHUB_REPO": "me/repo", "IMAGE_REPO": "me/img",
    })
    assert info["sha"] == SHA
    assert info["short_sha"] == "b38d9ed"
    assert info["image"] == f"me/img:{SHA}"
    assert info["pod"] == "prod-deploy-abc12"
    assert (info["namespace"], info["node"], info["environment"]) == ("prod-ns", "worker-1", "production")
    assert info["github_repo"] == "me/repo"


@pytest.mark.parametrize("value", ["", "   ", None])
def test_blank_sha_falls_back_to_dev(value):
    env = {} if value is None else {"GIT_SHA": value}
    assert get_build_info(env)["sha"] == "dev"


def test_uptime_is_measured_from_process_start():
    assert get_build_info({}, now=STARTED + 42)["uptime_seconds"] == 42


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_api_version_returns_json_that_is_never_cached(client, monkeypatch):
    monkeypatch.setenv("GIT_SHA", SHA)
    response = client.get("/api/version")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    body = response.get_json()
    assert body["sha"] == SHA and body["short_sha"] == "b38d9ed"
    assert {"pod", "image", "started_at", "uptime_seconds", "environment"} <= body.keys()


@pytest.mark.parametrize("path", ["/", "/services", "/health", "/linux-cron-job-creator"])
def test_every_page_shows_the_running_build(client, monkeypatch, path):
    monkeypatch.setenv("GIT_SHA", SHA)
    assert "b38d9ed" in client.get(path).get_data(as_text=True)