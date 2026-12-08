"""Send chat messages to Claude and get back a clean list of deadlines,
exams, events and notices. Long chats are read in parts; each part gets the
list found so far, so later messages (postponed, cancelled) can update it."""

from datetime import date

from anthropic import Anthropic

from chat_parser import Message

DEFAULT_MODEL = "claude-sonnet-5-5"
CHUNK_CHARS = 60_000      # ~20k tokens of chat per Claude call
MAX_CHARS = 240_000       # read at most this much (most recent messages)

CATEGORIES = ["exam", "assignment", "deadline", "class", "event",
              "holiday", "payment", "notice", "other"]

SYSTEM = """You read an Indian college/school/office WhatsApp group chat and pull out \
everything a member must not miss. Messages are in Hindi, Hinglish or English, full of \
jokes, memes, spam and forwards: ignore those.

Each message line looks like: [YYYY-MM-DD Day HH:MM] Sender: text

Find: exams/quizzes/vivas, assignment and lab-record submissions, form/fee/registration \
deadlines, payments, class or timetable changes, extra classes, events, fests, meetings, \
holidays, and important notices (no date needed for notices).

Rules:
- Resolve relative dates ("kal", "parso", "Monday ko", "next week", "aaj") using the date \
of the message that said it. Output dates as YYYY-MM-DD and times as 24h HH:MM.
- If something was postponed or changed later, keep ONE item with the newest date/time \
and say in details what changed (e.g. "Pehle 10 Dec tha, ab shift hua").
- If it was cancelled, keep it with status "cancelled".
- Trust the class rep / teacher / admin-style announcements more than rumours. If only a \
rumour or a question ("kal test hai kya?") with no confirmation, use confidence "low".
- One item per real thing. Merge duplicates. Do not invent anything not in the chat.
- Title: short, max ~8 words, in simple Hinglish/English (e.g. "DBMS Quiz", "OS Assignment 3 submit").
- details: 1-2 short lines with what matters: syllabus, venue, room, what to bring, \
how to submit, amount.
- source: who said it and when, like "Rahul (CR), 5 Dec".
- summary: 3-5 short bullet lines of the most important things, in Hinglish.

Always answer by calling the save_events tool with the COMPLETE updated list."""

TOOL = {
    "name": "save_events",
    "description": "Save the complete, updated list of items found in the chat.",
    "input_schema": {
        "type": "object",
        "properties": {
            "events": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "category": {"type": "string", "enum": CATEGORIES},
                        "date": {"type": "string", "description": "YYYY-MM-DD, or empty"},
                        "time": {"type": "string", "description": "HH:MM 24h, or empty"},
                        "end_time": {"type": "string", "description": "HH:MM 24h, or empty"},
                        "status": {"type": "string", "enum": ["active", "cancelled"]},
                        "details": {"type": "string"},
                        "source": {"type": "string"},
                        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                    },
                    "required": ["title", "category", "date", "time", "status",
                                 "details", "source", "confidence"],
                },
            },
            "summary": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["events", "summary"],
    },
}


def to_chunks(messages: list[Message], chunk_chars: int = CHUNK_CHARS,
              max_chars: int = MAX_CHARS) -> tuple[list[str], bool]:
    """Split message lines into chunks. Keeps the most recent max_chars.
    Returns (chunks, trimmed)."""
    lines = [m.line() for m in messages]
    total, keep = 0, []
    for line in reversed(lines):
        if total + len(line) + 1 > max_chars:
            break
        keep.append(line)
        total += len(line) + 1
    keep.reverse()
    trimmed = len(keep) < len(lines)

    chunks, cur, size = [], [], 0
    for line in keep:
        if size + len(line) + 1 > chunk_chars and cur:
            chunks.append("\n".join(cur))
            cur, size = [], 0
        cur.append(line)
        size += len(line) + 1
    if cur:
        # A tiny leftover is not worth its own Claude call: add it to the last part.
        if chunks and size < chunk_chars * 0.25:
            chunks[-1] += "\n" + "\n".join(cur)
        else:
            chunks.append("\n".join(cur))
    return chunks, trimmed


def _events_as_text(events: list[dict]) -> str:
    if not events:
        return "(none yet)"
    out = []
    for e in events:
        out.append(f"- {e.get('title')} | {e.get('category')} | {e.get('date') or '-'} "
                   f"{e.get('time') or ''} | {e.get('status')} | {e.get('details')} | "
                   f"{e.get('source')} | {e.get('confidence')}")
    return "\n".join(out)


def extract(messages: list[Message], api_key: str, today: date,
            model: str = DEFAULT_MODEL, group_name: str = "",
            progress=None) -> dict:
    """Returns {"events": [...], "summary": [...], "trimmed": bool, "parts": int}."""
    client = Anthropic(api_key=api_key)
    chunks, trimmed = to_chunks(messages)
    result = {"events": [], "summary": []}

    for i, chunk in enumerate(chunks, start=1):
        if progress:
            progress(i, len(chunks))
        intro = (f"Today's date: {today:%Y-%m-%d %A}.\n"
                 + (f"Group name: {group_name}\n" if group_name else "")
                 + (f"This is part {i} of {len(chunks)} of the chat, in time order.\n"
                    f"Items found in earlier parts (update, merge or cancel them if "
                    f"these messages change them):\n{_events_as_text(result['events'])}\n"
                    if len(chunks) > 1 else ""))
        resp = client.messages.create(
            model=model,
            max_tokens=8000,
            system=SYSTEM,
            tools=[TOOL],
            tool_choice={"type": "tool", "name": "save_events"},
            messages=[{"role": "user",
                       "content": f"{intro}\nCHAT:\n{chunk}"}],
        )
        for block in resp.content:
            if block.type == "tool_use" and block.name == "save_events":
                data = block.input
                result["events"] = list(data.get("events") or [])
                result["summary"] = list(data.get("summary") or result["summary"])
                break

    result["trimmed"] = trimmed
    result["parts"] = len(chunks)
    return result


def ask(question: str, messages: list[Message], api_key: str, today: date,
        model: str = DEFAULT_MODEL) -> str:
    """Answer a question about the group from the most recent messages."""
    client = Anthropic(api_key=api_key)
    chunks, _ = to_chunks(messages, chunk_chars=10**9, max_chars=150_000)
    chat = chunks[0] if chunks else ""
    resp = client.messages.create(
        model=model,
        max_tokens=800,
        system=("You answer questions about a WhatsApp group chat, using only the chat. "
                "Reply in the user's language (Hinglish if unsure), short and clear. "
                "Mention who said it and the date. If the chat does not say, say so "
                "honestly; never guess. If later messages changed the answer, give the "
                "latest one."),
        messages=[{"role": "user", "content":
                   f"Today's date: {today:%Y-%m-%d %A}\n\nCHAT:\n{chat}\n\n"
                   f"QUESTION: {question}"}],
    )
    return "".join(b.text for b in resp.content if b.type == "text").strip()
