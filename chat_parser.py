"""Parse an exported WhatsApp chat (.txt, or the .zip WhatsApp makes) into
a list of messages. Handles Android and iPhone export formats, 12h/24h time,
dd/mm and mm/dd dates, multi-line messages and system lines."""

import io
import re
import zipfile
from dataclasses import dataclass
from datetime import datetime

# Android: 08/12/26, 10:30 pm - Rahul: hello
ANDROID = re.compile(
    r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?"
    r"\s*([AaPp]\.?\s?[Mm]\.?)?\s+[-–]\s+(.*)$"
)
# iPhone: [08/12/26, 10:30:15 PM] Rahul: hello
IOS = re.compile(
    r"^\[(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?"
    r"\s*([AaPp]\.?\s?[Mm]\.?)?\]\s+(.*)$"
)

MEDIA_HINTS = ("<media omitted>", "image omitted", "video omitted", "sticker omitted",
               "audio omitted", "gif omitted", "document omitted", "<attached:")
SKIP_TEXTS = ("this message was deleted", "you deleted this message",
              "messages and calls are end-to-end encrypted")


@dataclass
class Message:
    when: datetime
    sender: str | None  # None for system lines ("Rahul added Priya")
    text: str

    def line(self) -> str:
        who = self.sender or "[system]"
        return f"[{self.when:%Y-%m-%d %a %H:%M}] {who}: {self.text}"


def _clean(line: str) -> str:
    for ch in ("‎", "‏", "﻿"):
        line = line.replace(ch, "")
    return line.replace(" ", " ").replace("\xa0", " ").rstrip("\r")


def read_upload(name: str, data: bytes) -> str:
    """Return the chat text from an uploaded .txt or .zip export."""
    if name.lower().endswith(".zip") or data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            txts = [n for n in z.namelist() if n.lower().endswith(".txt")]
            if not txts:
                raise ValueError("Zip ke andar koi .txt chat file nahi mili.")
            # iPhone names it _chat.txt; Android "WhatsApp Chat with X.txt"
            txts.sort(key=lambda n: (not n.endswith("_chat.txt"), -z.getinfo(n).file_size))
            data = z.read(txts[0])
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("File padh nahi paaye.")


def _day_first(raw_pairs: list[tuple[int, int]], default: bool = True) -> bool:
    """Decide if dates are dd/mm (India default) or mm/dd."""
    if any(a > 12 for a, _ in raw_pairs):
        return True
    if any(b > 12 for _, b in raw_pairs):
        return False
    return default


def parse_chat(text: str, day_first_default: bool = True) -> list[Message]:
    lines = [_clean(l) for l in text.splitlines()]
    heads = []  # (index, match)
    for i, line in enumerate(lines):
        m = IOS.match(line) or ANDROID.match(line)
        if m:
            heads.append((i, m))
    if not heads:
        return []

    day_first = _day_first([(int(m[1]), int(m[2])) for _, m in heads], day_first_default)

    messages: list[Message] = []
    for n, (i, m) in enumerate(heads):
        a, b, y, hh, mm = int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5])
        d, mo = (a, b) if day_first else (b, a)
        if y < 100:
            y += 2000
        ampm = (m[7] or "").lower().replace(".", "").replace(" ", "")
        if ampm == "pm" and hh != 12:
            hh += 12
        elif ampm == "am" and hh == 12:
            hh = 0
        try:
            when = datetime(y, mo, d, hh, mm)
        except ValueError:
            continue

        end = heads[n + 1][0] if n + 1 < len(heads) else len(lines)
        body = "\n".join([m[8]] + lines[i + 1:end]).strip()

        sender, msg = None, body
        if ": " in body.split("\n", 1)[0]:
            sender, msg = body.split(": ", 1)
            sender = sender.strip()

        low = msg.strip().lower()
        if not low or low == "null" or any(low.startswith(s) for s in SKIP_TEXTS):
            continue
        if any(h in low for h in MEDIA_HINTS):
            msg = "[photo/file]"
        messages.append(Message(when, sender, msg.strip()))
    return messages


def members(messages: list[Message]) -> int:
    return len({m.sender for m in messages if m.sender})
