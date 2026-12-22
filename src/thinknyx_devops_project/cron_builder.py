"""Build and validate Linux crontab entries.

Nothing in this module runs a command. It only produces text.
"""
import re
import shlex


class CronError(ValueError):
    """Invalid cron input. `field` names the form field at fault."""

    def __init__(self, message, field=None):
        super().__init__(message)
        self.field = field


RANGES = {
    "minute": (0, 59),
    "hour": (0, 23),
    "day_of_month": (1, 31),
    "month": (1, 12),
    "day_of_week": (0, 7),  # 0 and 7 are both Sunday
}
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]
DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
NAMES = {
    "month": {n[:3].lower(): i for i, n in enumerate(MONTH_NAMES, 1)},
    "day_of_week": {n[:3].lower(): i for i, n in enumerate(DAY_NAMES)},
}
SPECIALS = {
    "@reboot": "At system startup",
    "@yearly": "Once a year, on 1 January at 00:00",
    "@annually": "Once a year, on 1 January at 00:00",
    "@monthly": "On day 1 of every month at 00:00",
    "@weekly": "Every Sunday at 00:00",
    "@daily": "Every day at 00:00",
    "@midnight": "Every day at 00:00",
    "@hourly": "Every hour, on the hour",
}
# (label, minute, hour, day_of_month, month, day_of_week)
PRESETS = [
    ("Every minute", "*", "*", "*", "*", "*"),
    ("Every 5 minutes", "*/5", "*", "*", "*", "*"),
    ("Every hour", "0", "*", "*", "*", "*"),
    ("Every day at 02:00", "0", "2", "*", "*", "*"),
    ("Weekdays at 09:00", "0", "9", "*", "*", "1-5"),
    ("Every Sunday at 00:00", "0", "0", "*", "*", "0"),
    ("First of the month at 00:00", "0", "0", "1", "*", "*"),
]

_USER_RE = re.compile(r"[a-z_][a-z0-9_-]{0,31}")
_LOG_RE = re.compile(r"/[A-Za-z0-9_./-]+")


def _to_int(token, field):
    lo, hi = RANGES[field]
    token = token.lower()
    if re.fullmatch(r"[0-9]+", token):
        number = int(token)
    elif token in NAMES.get(field, {}):
        number = NAMES[field][token]
    else:
        raise CronError(f"{field}: '{token}' is not a valid value", field)
    if not lo <= number <= hi:
        raise CronError(f"{field}: {number} is outside {lo}-{hi}", field)
    return number


def validate_field(value, field):
    """Return the normalised (lower-case) field or raise CronError."""
    if field not in RANGES:
        raise ValueError(f"unknown cron field: {field}")
    value = (value or "").strip().lower()
    if not value:
        raise CronError(f"{field}: a value is required", field)
    for part in value.split(","):
        base, slash, step = part.partition("/")
        if slash and not re.fullmatch(r"[1-9][0-9]*", step):
            raise CronError(f"{field}: the step must be a positive number", field)
        if base == "*":
            continue
        low, dash, high = base.partition("-")
        start = _to_int(low, field)
        if dash:
            if _to_int(high, field) < start:
                raise CronError(f"{field}: the range '{base}' runs backwards", field)
        elif slash:
            raise CronError(f"{field}: a step needs * or a range, not '{base}'", field)
    return value


def _clean_command(command):
    command = (command or "").strip()
    if not command:
        raise CronError("command: a command is required", "command")
    if re.search(r"[\r\n\x00]", command):
        raise CronError("command: must be a single line", "command")
    # An unescaped % in a crontab means "newline / stdin", so escape it.
    return re.sub(r"(?<!\\)%", r"\\%", command)


def build_cron_line(minute="*", hour="*", day_of_month="*", month="*", day_of_week="*",
                    command="", *, user=None, log_file=None, special=None):
    """Return one crontab line. `user` adds the /etc/cron.d user column."""
    if special:
        special = special.strip().lower()
        if special not in SPECIALS:
            raise CronError(f"special: '{special}' is not a supported shortcut", "special")
        schedule = special
    else:
        values = (minute, hour, day_of_month, month, day_of_week)
        schedule = " ".join(validate_field(v, f) for f, v in zip(RANGES, values))
    cmd = _clean_command(command)
    parts = [schedule]
    if user:
        user = user.strip()
        if not _USER_RE.fullmatch(user):
            raise CronError("user: use a valid Linux username", "user")
        parts.append(user)
    if log_file:
        log_file = log_file.strip()
        if not _LOG_RE.fullmatch(log_file):
            raise CronError("log_file: use an absolute path with letters, digits, . _ - /", "log_file")
        cmd += f" >> {log_file} 2>&1"
    parts.append(cmd)
    return " ".join(parts)


def install_command(line):
    """Shell command that appends `line` to the current user's crontab."""
    return f"(crontab -l 2>/dev/null; printf '%s\\n' {shlex.quote(line)}) | crontab -"


def _label(token, field):
    number = int(token) if token.isdigit() else NAMES[field][token]
    return DAY_NAMES[number % 7] if field == "day_of_week" else MONTH_NAMES[number - 1]


def _spell(value, field):
    out = []
    for part in value.split(","):
        if part == "*" or "/" in part:
            return value  # steps are shown as written
        low, _, high = part.partition("-")
        out.append(f"{_label(low, field)} to {_label(high, field)}" if high else _label(low, field))
    return ", ".join(out)


def _time_text(minute, hour):
    if minute == "*" and hour == "*":
        return "Every minute"
    step = re.fullmatch(r"\*/(\d+)", minute)
    if step and hour == "*":
        return "Every minute" if step.group(1) == "1" else f"Every {step.group(1)} minutes"
    if minute.isdigit() and hour == "*":
        return f"At minute {int(minute)} of every hour"
    if minute.isdigit() and hour.isdigit():
        return f"At {int(hour):02d}:{int(minute):02d}"
    return f"At minute {minute} past hour {hour}"


def describe(minute="*", hour="*", day_of_month="*", month="*", day_of_week="*", special=None):
    """Plain-English summary of a schedule."""
    if special:
        return SPECIALS[special.strip().lower()]
    minute, hour, dom, month, dow = (
        validate_field(v, f)
        for f, v in zip(RANGES, (minute, hour, day_of_month, month, day_of_week))
    )
    text = _time_text(minute, hour)
    if dom != "*":
        text += f", on day {dom} of the month"
    if month != "*":
        text += f", in {_spell(month, 'month')}"
    if dow != "*":
        text += f", on {_spell(dow, 'day_of_week')}"
    if dom != "*" and dow != "*":
        text += " (runs when either the day of month or the weekday matches)"
    return text
