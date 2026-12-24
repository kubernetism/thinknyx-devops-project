import html

import pytest

from thinknyx_devops_project import app

URL = "/linux-cron-job-creator"
VALID_FORM = {
    "minute": "*/5", "hour": "*", "day_of_month": "*", "month": "*", "day_of_week": "*",
    "command": "/usr/local/bin/backup.sh", "user": "", "log_file": "",
}


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def post(client, **overrides):
    return client.post(URL, data={**VALID_FORM, **overrides})


@pytest.mark.parametrize("path", ["/", "/services", "/health"])
def test_existing_routes_still_work(client, path):
    assert client.get(path).status_code == 200


def test_get_shows_the_form_with_defaults(client):
    response = client.get(URL)
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Linux cron job creator" in body
    assert "Your crontab line appears here." in body


def test_valid_post_returns_the_line_and_meaning(client):
    response = post(client, log_file="/var/log/backup.log")
    body = html.unescape(response.get_data(as_text=True))
    assert response.status_code == 200
    assert "*/5 * * * * /usr/local/bin/backup.sh >> /var/log/backup.log 2>&1" in body
    assert "Every 5 minutes" in body
    assert "crontab -l" in body


def test_user_column_shows_cron_d_note_instead_of_install_command(client):
    response = post(client, user="root")
    body = html.unescape(response.get_data(as_text=True))
    assert response.status_code == 200
    assert "*/5 * * * * root /usr/local/bin/backup.sh" in body
    assert "/etc/cron.d/" in body
    assert "| crontab -" not in body


def test_percent_signs_are_escaped_in_the_result(client):
    response = post(client, command="date +%F > /tmp/d")
    assert r"date +\%F" in html.unescape(response.get_data(as_text=True))


def test_invalid_schedule_returns_400_and_keeps_the_input(client):
    response = post(client, minute="99")
    body = html.unescape(response.get_data(as_text=True))
    assert response.status_code == 400
    assert "outside 0-59" in body
    assert 'value="99"' in body
    assert "Your crontab line appears here." in body


def test_missing_command_returns_400(client):
    response = post(client, command="")
    assert response.status_code == 400
    assert "a command is required" in response.get_data(as_text=True)


def test_multiline_command_is_rejected(client):
    response = post(client, command="/bin/true\n* * * * * /bin/evil")
    assert response.status_code == 400


def test_user_input_is_html_escaped(client):
    payload = "<script>alert(1)</script>"
    response = post(client, command=payload)
    body = response.get_data(as_text=True)
    assert payload not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body


def test_other_methods_are_not_allowed(client):
    assert client.put(URL).status_code == 405


@pytest.mark.parametrize("path", ["/", "/services", "/health"])
def test_nav_links_to_the_cron_creator(client, path):
    body = client.get(path).get_data(as_text=True)
    assert f'href="{URL}"' in body


def test_home_has_the_gitops_cycle_panel(client):
    body = client.get("/").get_data(as_text=True)
    assert "The GitOps cycle" in body
    assert 'id="verdict"' in body
    assert "/api/version" in body