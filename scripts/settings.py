import os
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
KEYS = {"gif", "name", "date", "timezone", "shift", "lantern"}


@dataclass(frozen=True)
class Settings:
    gif: str
    name: str
    login: str
    date: str
    zone: ZoneInfo
    day: date
    shift: int
    lantern: bool
    corner: str


def pairs():
    result = {}
    for line in (ROOT / "live.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        key = " ".join(key.split())
        if not separator or (key not in KEYS and not key.startswith(("name ", "corner "))):
            sys.exit(f"live.txt has a line I do not understand: {line}")
        result[key] = value.strip()
    return result


def choice(found, key, options):
    value = found.get(key) or options[0]
    if value not in options:
        sys.exit(f"{key} must be one of: {', '.join(options)}")
    return value


def read():
    found = pairs()
    gif = os.environ.get("LIVE_GIF") or found.get("gif") or "hole"
    login = os.environ.get("GITHUB_REPOSITORY_OWNER") or "octocat"
    try:
        zone = ZoneInfo(found.get("timezone") or "UTC")
    except (KeyError, ValueError, OSError):
        sys.exit(f"Unknown timezone: {found['timezone']}")
    try:
        shift = int(found.get("shift") or 0)
    except ValueError:
        sys.exit("shift must be a whole number")
    corners = {key[7:].lower(): value for key, value in found.items() if key.startswith("corner ")}
    fixed = os.environ.get("LIVE_DATE")
    return Settings(
        gif=gif,
        name=found.get(f"name {gif}") or found.get("name") or login,
        login=login,
        date=choice(found, "date", ["off", "hijri", "gregorian"]),
        zone=zone,
        day=date.fromisoformat(fixed) if fixed else datetime.now(zone).date(),
        shift=shift,
        lantern=choice(found, "lantern", ["off", "on"]) == "on",
        corner=corners.get(login.lower(), ""),
    )
