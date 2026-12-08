"""A made-up class group chat for the demo button. Dates are relative to
today, so the demo always shows upcoming deadlines."""

from datetime import date, timedelta

GROUP_NAME = "CSE 3rd Year 🎓 Sec B"

# (days from today, time, sender, text). {d:+N} becomes the date N days from today.
_CHAT = [
    (-14, "09:12", "Rohan CR", "Good morning everyone 🙏 Mid-sem timetable aa gaya hai:\n"
                               "DBMS - {d:+6}\nOS - {d:+8}\nCN - {d:+10}\n"
                               "Sab exams 10 baje se, Block C"),
    (-14, "09:15", "Priya", "😭😭😭"),
    (-14, "09:16", "Aman", "<Media omitted>"),
    (-13, "20:40", "Karan", "Bhai koi DBMS ke notes bhejo please"),
    (-13, "20:41", "Sneha", "<Media omitted>"),
    (-12, "19:02", "Aman", "🎁 FREE RECHARGE 🎁 Sirf aaj ke liye ₹599 ka recharge free! "
                           "Link pe click karo aur 10 groups mein forward karo"),
    (-11, "10:05", "Rohan CR", "OS Assignment 3 ki last date {d:+3} hai, raat 11:59 tak "
                               "Google Classroom pe submit karna hai. Late submission accept "
                               "nahi hoga - Sharma sir"),
    (-11, "10:07", "Karan", "ok"),
    (-10, "18:30", "Neha", "Kya kal lab hai?"),
    (-10, "18:45", "Rohan CR", "Haan kal CN lab hai 2 baje, record leke aana"),
    (-9, "13:20", "Aman", "<Media omitted>"),
    (-9, "13:21", "Priya", "😂😂😂 legend"),
    (-7, "11:20", "Rohan CR", "Important ⚠️ Exam fees ki last date {d:+5} hai. ₹1500, ERP "
                              "portal se pay karna hai. Uske baad ₹200 fine lagega"),
    (-6, "16:10", "Priya", "Guys Tech fest 'Tarang' {d:+12} aur {d:+13} ko hai 🎉 Hackathon "
                           "ka registration college website pe hai"),
    (-5, "21:00", "Aman", "This message was deleted"),
    (-4, "10:30", "Rohan CR", "Update: DBMS exam postpone ho gaya hai 🙌 Ab {d:+7} ko hoga, "
                              "same time 10 baje. Baaki exams same rahenge"),
    (-4, "10:31", "Karan", "🥳🥳🥳"),
    (-1, "19:45", "Sneha", "Parso maths ki extra class hai kya?"),
    (-1, "19:50", "Neha", "Shayad 4 baje, pakka nahi pata"),
    (-1, "21:10", "Karan", "Koi OS assignment ka question 4 samjha do 🙏"),
    (-1, "21:12", "Priya", "Bhai mujhe bhi nahi aaya 😂"),
    (0, "08:30", "Rohan CR", "Good morning! Kal ki 9 baje wali OS class cancel hai, sir leave "
                             "pe hain. Aur {d:+9} ko college band rahega (holiday) 🎉"),
    (0, "08:31", "Aman", "Best news 😂"),
    (0, "10:00", "Priya", "Library books {d:+4} tak return karni hain warna ₹10 per day fine"),
]


def demo_chat_text(today: date) -> str:
    """Build the chat in Android export format."""
    lines = []
    for days, hhmm, sender, text in _CHAT:
        d = today + timedelta(days=days)
        h, m = map(int, hhmm.split(":"))
        ampm = "am" if h < 12 else "pm"
        h12 = h % 12 or 12

        def fill(t: str) -> str:
            out = t
            for n in range(-30, 31):
                out = out.replace("{d:%+d}" % n, (today + timedelta(days=n)).strftime("%d %b"))
            return out

        lines.append(f"{d:%d/%m/%y}, {h12}:{m:02d} {ampm} - {sender}: {fill(text)}")
    return "\n".join(lines)
