from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from .config import MAX_AGE_DAYS

_RELATIVE = re.compile(
    r"^(?:posted\s+)?(\d+)\s*(m|min|mins|minute|minutes|h|hr|hour|hours|d|day|days|w|wk|week|weeks)\s+ago$",
    re.I,
)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_posted(*values: object) -> datetime | None:
    for raw in values:
        parsed = _parse_one(raw)
        if parsed:
            return parsed
    return None


def is_fresh(posted_at: datetime | None, *, allow_missing: bool = False) -> bool:
    if posted_at is None:
        return allow_missing
    return posted_at >= now_utc() - timedelta(days=MAX_AGE_DAYS)


def extract_posted_from_text(text: str) -> datetime | None:
    if not text:
        return None
    for match in re.finditer(
        r"(\d+)\s*(minutes?|mins?|hours?|hrs?|days?|weeks?|m|h|d|w)\s+ago",
        text,
        flags=re.I,
    ):
        parsed = parse_posted(f"{match.group(1)} {match.group(2)} ago")
        if parsed:
            return parsed
    lower = text.lower()
    if "yesterday" in lower:
        return now_utc() - timedelta(days=1)
    if re.search(r"\b(today|just now)\b", lower):
        return now_utc()
    return None


def _parse_one(value: object) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return _from_epoch(float(value))
    text = str(value).strip()
    if not text:
        return None
    if text.isdigit():
        return _from_epoch(float(text))

    lower = text.lower()
    if lower in {"today", "just now", "now", "a moment ago"}:
        return now_utc()
    if lower in {"yesterday"}:
        return now_utc() - timedelta(days=1)

    relative = _RELATIVE.match(text.replace("posted ", ""))
    if relative:
        amount = int(relative.group(1))
        unit = relative.group(2).lower()
        if unit.startswith("w"):
            return now_utc() - timedelta(weeks=amount)
        if unit.startswith("d"):
            return now_utc() - timedelta(days=amount)
        if unit.startswith("h"):
            return now_utc() - timedelta(hours=amount)
        return now_utc() - timedelta(minutes=amount)

    display = re.match(r"^(\d+)\s*d(?:ays?)?\s+ago$", lower)
    if display:
        return now_utc() - timedelta(days=int(display.group(1)))

    iso = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(iso)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        pass

    try:
        parsed = parsedate_to_datetime(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _from_epoch(value: float) -> datetime | None:
    if value > 1_000_000_000_000:
        value = value / 1000
    if value < 1_000_000_000:
        return None
    return datetime.fromtimestamp(value, tz=timezone.utc)
