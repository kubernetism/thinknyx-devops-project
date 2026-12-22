import shlex

import pytest

from thinknyx_devops_project.cron_builder import (
    PRESETS, CronError, build_cron_line, describe, install_command, validate_field,
)

VALID = [
    ("minute", "*"), ("minute", "*/5"), ("minute", "0"), ("minute", "59"),
    ("minute", "0,15,30,45"), ("minute", "10-20"), ("minute", "10-30/5"),
    ("hour", "23"), ("day_of_month", "1"), ("day_of_month", "31"),
    ("month", "jan"), ("month", "JAN-mar"), ("month", "12"),
    ("day_of_week", "mon-fri"), ("day_of_week", "7"), ("day_of_week", "sun,sat"),
]

INVALID = [
    ("minute", "60"), ("minute", "-1"), ("minute", ""), ("minute", "   "),
    ("minute", "1,,2"), ("minute", "5/15"), ("minute", "*/0"), ("minute", "*/x"),
    ("minute", "*/5/2"), ("minute", "30-10"), ("minute", "1-2-3"), ("minute", "*-5"),
    ("minute", "mon"), ("minute", "\u0663"),
    ("hour", "24"), ("day_of_month", "0"), ("day_of_month", "32"),
    ("month", "0"), ("month", "13"), ("month", "foo"),
    ("day_of_week", "8"), ("day_of_week", "fri-mon"),
]


@pytest.mark.parametrize("field,value", VALID)
def test_valid_fields_are_accepted_and_lowercased(field, value):
    assert validate_field(value, field) == value.lower()


@pytest.mark.parametrize("field,value", INVALID)
def test_invalid_fields_are_rejected_with_the_field_name(field, value):
    with pytest.raises(CronError) as exc:
        validate_field(value, field)
    assert exc.value.field == field


def test_whitespace_around_a_field_is_stripped():
    assert validate_field("  5  ", "minute") == "5"


def test_unknown_field_name_is_a_programming_error():
    with pytest.raises(ValueError):
        validate_field("1", "year")


def test_basic_line():
    line = build_cron_line("*/5", "*", "*", "*", "*", "/usr/bin/backup.sh")
    assert line == "*/5 * * * * /usr/bin/backup.sh"


def test_command_is_stripped():
    assert build_cron_line("0", "2", command="  /bin/true  ") == "0 2 * * * /bin/true"


def test_percent_signs_are_escaped_once():
    assert build_cron_line("0", "0", command="date +%F") == r"0 0 * * * date +\%F"
    assert build_cron_line("0", "0", command=r"date +\%F") == r"0 0 * * * date +\%F"


def test_log_file_redirects_stdout_and_stderr():
    line = build_cron_line("0", "1", command="/bin/job", log_file="/var/log/job.log")
    assert line == "0 1 * * * /bin/job >> /var/log/job.log 2>&1"


def test_user_column_goes_between_schedule_and_command():
    assert build_cron_line("0", "2", command="/bin/job", user="root") == "0 2 * * * root /bin/job"


def test_special_shortcut_replaces_the_five_fields():
    assert build_cron_line(command="/bin/job", special="@daily") == "@daily /bin/job"
    assert build_cron_line(command="/bin/job", special="@REBOOT", user="root") == "@reboot root /bin/job"


def test_unknown_special_is_rejected():
    with pytest.raises(CronError) as exc:
        build_cron_line(command="/bin/job", special="@sometimes")
    assert exc.value.field == "special"


@pytest.mark.parametrize("command", ["", "   ", None, "a\nb", "a\rb", "a\x00b", "ok\n* * * * * rm -rf /"])
def test_bad_commands_are_rejected(command):
    with pytest.raises(CronError) as exc:
        build_cron_line("0", "0", command=command)
    assert exc.value.field == "command"


@pytest.mark.parametrize("user", ["Root!", "ro ot", "-root", "a" * 33, "root;id"])
def test_bad_users_are_rejected(user):
    with pytest.raises(CronError) as exc:
        build_cron_line("0", "0", command="/bin/job", user=user)
    assert exc.value.field == "user"


@pytest.mark.parametrize("path", ["relative.log", "/tmp/x; rm -rf /", "/tmp/a b.log", "/tmp/$(id).log", "/tmp/`id`"])
def test_unsafe_log_paths_are_rejected(path):
    with pytest.raises(CronError) as exc:
        build_cron_line("0", "0", command="/bin/job", log_file=path)
    assert exc.value.field == "log_file"


def test_schedule_errors_are_reported_before_building():
    with pytest.raises(CronError) as exc:
        build_cron_line("99", "0", command="/bin/job")
    assert exc.value.field == "minute"


@pytest.mark.parametrize("args,expected", [
    (("*", "*", "*", "*", "*"), "Every minute"),
    (("*/5", "*", "*", "*", "*"), "Every 5 minutes"),
    (("*/1", "*", "*", "*", "*"), "Every minute"),
    (("0", "*", "*", "*", "*"), "At minute 0 of every hour"),
    (("30", "2", "*", "*", "*"), "At 02:30"),
    (("0", "9", "*", "*", "1-5"), "At 09:00, on Monday to Friday"),
    (("0", "0", "*", "*", "0"), "At 00:00, on Sunday"),
    (("0", "0", "*", "*", "7"), "At 00:00, on Sunday"),
    (("0", "0", "1", "*", "*"), "At 00:00, on day 1 of the month"),
    (("0", "0", "*", "jan,jul", "*"), "At 00:00, in January, July"),
    (("0,30", "*/2", "*", "*", "*"), "At minute 0,30 past hour */2"),
])
def test_describe(args, expected):
    assert describe(*args) == expected


def test_describe_warns_when_day_of_month_and_weekday_are_both_set():
    assert "either the day of month or the weekday" in describe("0", "0", "1", "*", "mon")


def test_describe_special():
    assert describe(special="@reboot") == "At system startup"


def test_describe_rejects_invalid_schedules():
    with pytest.raises(CronError):
        describe("61", "0")


def test_install_command_quotes_the_line_safely():
    line = build_cron_line("0", "0", command="echo \"it's done\"")
    cmd = install_command(line)
    assert shlex.quote(line) in cmd
    assert cmd.startswith("(crontab -l 2>/dev/null; printf '%s\\n' ")
    assert cmd.endswith(") | crontab -")


@pytest.mark.parametrize("preset", PRESETS, ids=[p[0] for p in PRESETS])
def test_every_preset_builds_and_describes(preset):
    _, minute, hour, dom, month, dow = preset
    assert build_cron_line(minute, hour, dom, month, dow, command="/bin/true")
    assert describe(minute, hour, dom, month, dow)
