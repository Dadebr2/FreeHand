"""Calendar rules for /automate. All persisted instants are UTC epoch seconds."""
from datetime import date, datetime, time, timedelta, timezone, tzinfo
import re
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = timezone.utc
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


class ScheduleError(ValueError):
    """An error safe to show as local command output."""


def zone(name: str) -> tzinfo:
    if name == "UTC":
        return UTC
    if re.fullmatch(r"[+-](?:[01][0-9]|2[0-3]):[0-5][0-9]", name):
        minutes = 60 * int(name[1:3]) + int(name[4:])
        return timezone(timedelta(minutes=minutes if name[0] == "+" else -minutes))
    if not re.fullmatch(r"[A-Za-z0-9_+.-]+(?:/[A-Za-z0-9_+.-]+)*", name) or {".", ".."} & set(name.split("/")):
        raise ScheduleError("Use UTC, a numeric offset like +05:30, or an IANA time zone.")
    try:
        return ZoneInfo.no_cache(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ScheduleError("Unknown time zone. Use UTC or an offset, or install IANA tzdata support.") from None


def timestamp(value: datetime) -> int:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("The schedule clock must return an aware datetime.")
    return int(value.timestamp())


def iso(value: int, tz: tzinfo = UTC) -> str:
    return datetime.fromtimestamp(value, UTC).astimezone(tz).isoformat(timespec="seconds")


def wall_times(day: date, at: str, tz: tzinfo) -> list[int]:
    local = datetime.combine(day, time.fromisoformat(at))
    # Round-trip detects nonexistent times; a repeated time has two distinct UTC instants.
    instants = set()
    for fold in (0, 1):
        dt = local.replace(tzinfo=tz, fold=fold).astimezone(UTC)
        if dt.astimezone(tz).replace(tzinfo=None) == local:
            instants.add(timestamp(dt))
    return sorted(instants)


def rule(parts: list[str], tz_name: str | None) -> dict[str, Any]:
    kind, *args = parts
    tz = zone(tz_name or "UTC")
    spec: dict[str, Any] = {"kind": kind, "zone": tz_name or "UTC"}
    if kind == "once" and len(args) == 1:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?(?:Z|[+-][0-9]{2}:[0-9]{2})?",
                            args[0]):
            raise ScheduleError("Use an ISO date and time, such as 2030-01-07T09:00Z.")
        try:
            offset = re.search(r"[+-][0-9]{2}:[0-9]{2}$", args[0])
            if offset is not None:
                zone(offset[0])
            date_time = datetime.fromisoformat(args[0].replace("Z", "+00:00"))
            if not 2000 <= date_time.year <= 9998:
                raise ValueError
        except ValueError:
            raise ScheduleError("Invalid date or time.") from None
        if date_time.tzinfo is not None:
            if tz_name is not None:
                raise ScheduleError("Choose either an offset in the timestamp or --tz.")
            spec["zone"] = offset[0] if offset else "UTC"
            spec["at"] = timestamp(date_time)
        else:
            if tz_name is None:
                raise ScheduleError("Give the date an offset or use --tz.")
            candidates = wall_times(date_time.date(), date_time.time().isoformat(), tz)
            if len(candidates) != 1:
                raise ScheduleError("That local time is skipped or repeated; use an explicit timestamp with offset.")
            spec["at"] = candidates[0]
        return spec
    if kind == "every" and len(args) == 1 and (match := re.fullmatch(r"([1-9][0-9]{0,3})([mhd])", args[0])):
        seconds = int(match[1]) * {"m": 60, "h": 3600, "d": 86400}[match[2]]
        if 300 <= seconds <= 31 * 86400:
            return {**spec, "seconds": seconds}
        raise ScheduleError("Intervals must be between 5 minutes and 31 days.")
    if (kind == "daily" and len(args) == 1) or (kind == "weekly" and len(args) == 2 and args[0] in WEEKDAYS):
        if re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", args[-1]):
            return {**spec, "time": args[-1], "weekday": WEEKDAYS.index(args[0]) if kind == "weekly" else None}
    raise ScheduleError("Use once ISO, every 5m, daily HH:MM, or weekly mon HH:MM.")


def calendar_at(spec: dict[str, Any], pivot: int, *, future: bool) -> int:
    tz = zone(spec["zone"])
    day = datetime.fromtimestamp(pivot, UTC).astimezone(tz).date()
    # A weekly rule may skip a date during a clock change, so search through the following week as well.
    for i in range(16):
        candidate = day + timedelta(days=i if future else -i)
        if spec["weekday"] is not None and candidate.weekday() != spec["weekday"]:
            continue
        instants = wall_times(candidate, spec["time"], tz)
        if instants and (instants[0] > pivot if future else instants[0] <= pivot):
            return instants[0]
    raise ScheduleError("No calendar occurrence can be resolved in this time zone.")


def next_at(spec: dict[str, Any], now: int, anchor: int | None = None) -> int | None:
    if spec["kind"] == "once":
        return spec["at"] if spec["at"] > now else None
    if spec["kind"] == "every":
        interval = spec["seconds"]
        return now + interval if anchor is None else anchor + max(0, (now - anchor) // interval + 1) * interval
    return calendar_at(spec, now, future=True)


def last_due(spec: dict[str, Any], due: int, now: int) -> int:
    if spec["kind"] == "once":
        return due
    if spec["kind"] == "every":
        return due + (now - due) // spec["seconds"] * spec["seconds"]
    return max(due, calendar_at(spec, now, future=False))
