"""Turn extracted items into Google Calendar links and one .ics file
(the .ics opens in Google Calendar, iPhone Calendar and Outlook)."""

from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote, urlencode
import hashlib

IST = timezone(timedelta(hours=5, minutes=30))
REMIND_DAY_BEFORE = {"exam", "assignment", "deadline", "payment"}


def _parse(ev: dict):
    """Return (start_date, start_dt|None, end_dt|None) or None if no date."""
    try:
        d = datetime.strptime((ev.get("date") or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None
    start = end = None
    t = (ev.get("time") or "").strip()
    if t:
        try:
            start = datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M")
        except ValueError:
            start = None
    if start:
        et = (ev.get("end_time") or "").strip()
        try:
            end = datetime.strptime(f"{d} {et}", "%Y-%m-%d %H:%M") if et else None
        except ValueError:
            end = None
        if not end or end <= start:
            end = start + timedelta(hours=1)
    return d, start, end


def event_date(ev: dict) -> date | None:
    p = _parse(ev)
    return p[0] if p else None


def _description(ev: dict) -> str:
    parts = [ev.get("details") or ""]
    if ev.get("source"):
        parts.append(f"Source: {ev['source']}")
    parts.append("Group Decoder se add kiya gaya")
    return "\n".join(p for p in parts if p)


def google_link(ev: dict) -> str | None:
    p = _parse(ev)
    if not p:
        return None
    d, start, end = p
    if start:
        dates = f"{start:%Y%m%dT%H%M%S}/{end:%Y%m%dT%H%M%S}"
    else:
        dates = f"{d:%Y%m%d}/{d + timedelta(days=1):%Y%m%d}"
    params = {
        "action": "TEMPLATE",
        "text": ev.get("title") or "Reminder",
        "dates": dates,
        "details": _description(ev),
        "ctz": "Asia/Kolkata",
    }
    return "https://calendar.google.com/calendar/render?" + urlencode(params, safe="/", quote_via=quote)


def _esc(s: str) -> str:
    return (s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r", "").replace("\n", "\\n"))


def _fold(line: str) -> str:
    """iCalendar lines must be at most 75 bytes; continue with a leading space."""
    out, cur, size = [], "", 0
    for ch in line:
        b = len(ch.encode("utf-8"))
        limit = 75 if not out else 74
        if size + b > limit:
            out.append(cur)
            cur, size = "", 0
        cur += ch
        size += b
    out.append(cur)
    return "\r\n ".join(out)


def make_ics(events: list[dict]) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Group Decoder//EN",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for ev in events:
        if ev.get("status") == "cancelled":
            continue
        p = _parse(ev)
        if not p:
            continue
        d, start, end = p
        uid = hashlib.sha1(f"{ev.get('title')}|{ev.get('date')}|{ev.get('time')}"
                           .encode()).hexdigest()[:16] + "@group-decoder"
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}"]
        if start:
            s = start.replace(tzinfo=IST).astimezone(timezone.utc)
            e = end.replace(tzinfo=IST).astimezone(timezone.utc)
            lines += [f"DTSTART:{s:%Y%m%dT%H%M%SZ}", f"DTEND:{e:%Y%m%dT%H%M%SZ}"]
        else:
            lines += [f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
                      f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}"]
        lines += [f"SUMMARY:{_esc(ev.get('title') or 'Reminder')}",
                  f"DESCRIPTION:{_esc(_description(ev))}"]
        if ev.get("category") in REMIND_DAY_BEFORE:
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY",
                      f"DESCRIPTION:{_esc(ev.get('title') or 'Reminder')}",
                      "TRIGGER:-P1D", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(l) for l in lines) + "\r\n"
