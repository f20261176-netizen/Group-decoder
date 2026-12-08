# 📅 Group Decoder

**Class ke WhatsApp group ke 1000 messages → 1 minute mein saari deadlines, seedha Google Calendar mein.**

Group mein exam ki date, assignment ki last date aur fees ka notice 500 memes ke beech kho jaate hain. Group Decoder chat export padhta hai aur Claude ki madad se nikaal deta hai:

- 📝 Exams, 📚 assignments, ⏰ deadlines, 💰 fees, 🎉 events, 🏖️ holidays, 📢 notices
- **"Kal", "parso", "Monday ko"** jaisi baatein asli date mein badal deta hai
- **Postpone ya cancel** hua toh sirf latest update dikhata hai
- Afwaah ("kal test hai kya?") ko ⚠️ "pakka nahi" mark karta hai
- Har item pe **➕ Google Calendar** button, ya saare ek saath **.ics** file mein (exam/deadline ka 1 din pehle reminder ke saath)
- 💬 **Group se poocho:** "OS assignment kahan submit karna hai?" Jawab ke saath bhi aata hai ki kisne aur kab bola tha
- Hindi, Hinglish, English: sab samajhta hai. Android aur iPhone dono ke export chalte hain.
- 🎬 **Demo chat** button: bina apni chat ke bhi try kar sakte ho

---

## 🚀 Live karna (sirf phone se bhi ho jaata hai, ~10 minute)

### 1. Claude API key
**console.anthropic.com** pe login karo (Builder Club credits waala account) → **API Keys → Create Key** → copy kar lo (`sk-ant-...`).

### 2. Code GitHub pe
GitHub pe naya **Public** repo banao (jaise `group-decoder`) → **uploading an existing file** → ye saari files daalo:
`app.py`, `chat_parser.py`, `extractor.py`, `calendar_utils.py`, `demo_chat.py`, `requirements.txt`, `README.md` → **Commit changes**.

### 3. Streamlit pe free deploy
1. **share.streamlit.io** kholo → **Continue with GitHub** se login karo.
2. **Create app** → "Deploy a public app from GitHub" select karo.
3. Repository: `tera-username/group-decoder`, Branch: `main`, Main file: `app.py`.
4. **Advanced settings → Secrets** mein ye likho:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-yahan-apni-key"
   ```
5. **Deploy** daba do. 2-3 minute mein link mil jaayega, jaise `group-decoder.streamlit.app` 🎉

Ab ye link class ke group mein share karo!

### Credits bachane ke liye (optional)
Secrets mein ye bhi daal sakte ho:
```toml
CLAUDE_MODEL = "claude-haiku-5-5"   # sasta model
APP_PASSWORD = "cse2026"            # sirf jinko password pata hai woh use kar paayenge
```
Console ke **Usage** page pe kharcha dekhte rehna.

---

## 💻 Laptop pe chalana (optional)
```bash
pip install -r requirements.txt
# Mac/Linux:  export ANTHROPIC_API_KEY=sk-ant-...
# Windows:    set ANTHROPIC_API_KEY=sk-ant-...
streamlit run app.py
```

## 📲 Chat export kaise karein
- **Android:** group → **⋮** → **More** → **Export chat** → **Without media**
- **iPhone:** group ke naam pe tap → **Export Chat** → **Without Media**

## 🔒 Privacy
Chat sirf decode karne ke liye Claude API ko bheji jaati hai. App khud kuch save nahi karta, na koi database hai.

## 🧩 Files
| File | Kaam |
|---|---|
| `app.py` | Website (Streamlit) |
| `chat_parser.py` | WhatsApp export padhna: Android/iPhone, 12h/24h, multi-line messages |
| `extractor.py` | Claude se deadlines nikalwana; lambi chat ko hisson mein padhna |
| `calendar_utils.py` | Google Calendar links aur .ics file |
| `demo_chat.py` | Demo ke liye ek nakli class group chat |

## ✅ Builder Club submission checklist
- [ ] Apni class ke group mein link share karo, 20-30 logon se use karwao
- [ ] Unse feedback lo ("kitni deadlines yaad dilayi?")
- [ ] 1-2 min ka demo video: chat upload → deadlines → Calendar mein add
- [ ] Live link + GitHub link form mein daalo

## 🔮 Aage kya
- Har hafte group ka automatic summary
- Telegram/Discord groups ka support
- Seedha Google Calendar mein sync (login ke saath)
