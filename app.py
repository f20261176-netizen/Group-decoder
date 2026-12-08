"""Group Decoder: upload a WhatsApp group chat export, get every deadline,
exam and notice, with one-tap "Add to Google Calendar".

Run locally:  streamlit run app.py
"""

import os
import re
from datetime import datetime, timedelta, timezone

import streamlit as st

from calendar_utils import event_date, google_link, make_ics
from chat_parser import members, parse_chat, read_upload
from demo_chat import GROUP_NAME as DEMO_GROUP, demo_chat_text
from extractor import ask, extract

IST = timezone(timedelta(hours=5, minutes=30))
ICON = {"exam": "📝", "assignment": "📚", "deadline": "⏰", "class": "🏫", "event": "🎉",
        "holiday": "🏖️", "payment": "💰", "notice": "📢", "other": "📌"}

st.set_page_config(page_title="Group Decoder", page_icon="📅", layout="centered")


def secret(name: str, default: str = "") -> str:
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)


API_KEY = secret("ANTHROPIC_API_KEY")
MODEL = secret("CLAUDE_MODEL", "claude-sonnet-5-5")
APP_PASSWORD = secret("APP_PASSWORD")
today = datetime.now(IST).date()

# ---------- header ----------
st.title("📅 Group Decoder")
st.markdown("Class group ke **1000 messages** mein se saari **deadlines, exams aur notices** "
            "1 minute mein, seedha tumhare **Google Calendar** mein.")

if not API_KEY:
    st.error("ANTHROPIC_API_KEY set nahi hai. README dekho.")
    st.stop()

if APP_PASSWORD:
    if st.session_state.get("ok_pw") != APP_PASSWORD:
        pw = st.text_input("App password", type="password")
        if pw != APP_PASSWORD:
            st.stop()
        st.session_state["ok_pw"] = pw

with st.expander("📲 Chat export kaise karein?"):
    st.markdown(
        "**Android:** group kholo → upar **⋮** → **More** → **Export chat** → "
        "**Without media** → file save karo.\n\n"
        "**iPhone:** group ke naam pe tap karo → neeche **Export Chat** → "
        "**Without Media** → **Save to Files**.\n\n"
        "Jo **.txt** ya **.zip** file mile, wahi yahan upload karo."
    )

# ---------- input ----------
col1, col2 = st.columns([3, 2])
with col1:
    up = st.file_uploader("Chat file (.txt ya .zip)", type=["txt", "zip"])
with col2:
    st.write("")
    st.write("")
    if st.button("🎬 Demo chat try karo", use_container_width=True):
        st.session_state["demo"] = True
        st.session_state.pop("result", None)

text, group_name, source_id = None, "", None
if up is not None:
    st.session_state["demo"] = False
    try:
        text = read_upload(up.name, up.getvalue())
    except Exception as e:
        st.error(f"File nahi khuli: {e}")
        st.stop()
    m = re.search(r"WhatsApp Chat (?:with|-)\s*(.+?)\.(txt|zip)$", up.name, re.I)
    group_name = m.group(1) if m else ""
    source_id = f"{up.name}-{up.size}"
elif st.session_state.get("demo"):
    text, group_name, source_id = demo_chat_text(today), DEMO_GROUP, "demo"

if text is None:
    st.caption("🔒 Tumhari chat sirf decode karne ke liye Claude ko bheji jaati hai. "
               "Ye app kuch bhi save nahi karta.")
    st.stop()

if st.session_state.get("source_id") != source_id:
    st.session_state["source_id"] = source_id
    st.session_state.pop("result", None)

messages = parse_chat(text)
if not messages:
    st.error("Is file mein WhatsApp messages nahi mile. Kya ye sahi chat export hai?")
    st.stop()

first, last = messages[0].when.date(), messages[-1].when.date()
st.success(f"✅ **{len(messages)} messages** mile · {members(messages)} log · "
           f"{first:%d %b %Y} se {last:%d %b %Y}"
           + (f" · *{group_name}*" if group_name else ""))

default_start = max(first, last - timedelta(days=30))
rng = st.date_input("Kaunse dino ke messages padhne hain?", value=(default_start, last),
                    min_value=first, max_value=last, format="DD/MM/YYYY")
start, end = (rng if isinstance(rng, (list, tuple)) and len(rng) == 2 else (first, last))
picked = [m for m in messages if start <= m.when.date() <= end]
st.caption(f"{len(picked)} messages padhe jaayenge.")

if st.button("🔍 Decode karo", type="primary", use_container_width=True,
             disabled=not picked):
    bar = st.progress(0.0, text="Claude chat padh raha hai…")

    def progress(i, n):
        bar.progress((i - 1) / n, text=f"Claude chat padh raha hai… (hissa {i}/{n})")

    try:
        st.session_state["result"] = extract(picked, API_KEY, today, MODEL,
                                             group_name, progress)
    except Exception as e:
        bar.empty()
        st.error(f"Kuch gadbad ho gayi: {e}")
        st.stop()
    bar.empty()

# ---------- results ----------
res = st.session_state.get("result")
if res:
    events = res["events"]
    if res.get("trimmed"):
        st.warning("Chat bahut lambi thi, isliye sirf sabse naye messages padhe gaye. "
                   "Upar date range chhoti karke dobara try kar sakte ho.")

    if res.get("summary"):
        st.subheader("🧠 Short mein")
        st.markdown("\n".join(f"- {s}" for s in res["summary"]))

    def sort_key(e):
        return (event_date(e) or today, e.get("time") or "99:99")

    upcoming = sorted([e for e in events if e.get("status") != "cancelled"
                       and event_date(e) and event_date(e) >= today], key=sort_key)
    notices = [e for e in events if e.get("status") != "cancelled" and not event_date(e)]
    past = sorted([e for e in events if e.get("status") != "cancelled"
                   and event_date(e) and event_date(e) < today], key=sort_key, reverse=True)
    cancelled = [e for e in events if e.get("status") == "cancelled"]

    def when_text(e) -> str:
        d = event_date(e)
        if not d:
            return ""
        s = d.strftime("%a, %d %b")
        if e.get("time"):
            try:
                s += " · " + datetime.strptime(e["time"], "%H:%M").strftime("%I:%M %p").lstrip("0")
            except ValueError:
                pass
        left = (d - today).days
        tag = ("🔴 **Aaj**" if left == 0 else "🟠 **Kal**" if left == 1
               else f"🟡 {left} din baaki" if left <= 7 else f"{left} din baaki" if left > 0
               else "")
        return f"{s}  {tag}"

    def card(e, with_button=True, key=""):
        with st.container(border=True):
            st.markdown(f"#### {ICON.get(e.get('category'), '📌')} {e.get('title')}")
            w = when_text(e)
            if w:
                st.markdown(w)
            if e.get("details"):
                st.write(e["details"])
            meta = e.get("source") or ""
            if e.get("confidence") == "low":
                meta += "  ·  ⚠️ Pakka nahi hai, group mein confirm kar lena"
            if meta:
                st.caption(meta)
            link = google_link(e) if with_button else None
            if link:
                st.link_button("➕ Google Calendar mein daalo", link, use_container_width=True)

    st.subheader(f"📌 Aane waale ({len(upcoming)})")
    if upcoming:
        ics = make_ics(upcoming)
        st.download_button("📥 Saare ek saath Calendar mein (.ics file)", data=ics,
                           file_name="group-deadlines.ics", mime="text/calendar",
                           use_container_width=True)
        for i, e in enumerate(upcoming):
            card(e, key=f"u{i}")
    else:
        st.info("Koi aane waali deadline nahi mili 🎉")

    if notices:
        st.subheader(f"📢 Zaroori notices ({len(notices)})")
        for i, e in enumerate(notices):
            card(e, with_button=False, key=f"n{i}")

    if cancelled:
        with st.expander(f"❌ Cancel ho gaye ({len(cancelled)})"):
            for i, e in enumerate(cancelled):
                card(e, with_button=False, key=f"c{i}")

    if past:
        with st.expander(f"🕓 Beet gaye ({len(past)})"):
            for i, e in enumerate(past):
                card(e, with_button=False, key=f"p{i}")

    # ---------- Q&A ----------
    st.divider()
    st.subheader("💬 Group se kuch bhi poocho")
    q = st.text_input("Jaise: \"OS assignment kahan submit karna hai?\"",
                      label_visibility="visible")
    if st.button("Poocho") and q.strip():
        with st.spinner("Dhoondh raha hoon…"):
            try:
                st.info(ask(q, picked, API_KEY, today, MODEL))
            except Exception as e:
                st.error(f"Kuch gadbad ho gayi: {e}")

st.caption("🔒 Tumhari chat sirf decode karne ke liye Claude ko bheji jaati hai. "
           "Ye app kuch bhi save nahi karta. · Built with Claude")
