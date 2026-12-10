import streamlit as st
from groq import Groq
from ddgs import DDGS
# import speech_recognition as sr
from gtts import gTTS
import io
# from pydub import AudioSegment
import os
import tempfile
import hashlib
import sqlite3
import datetime
import base64
from google import genai
from groq import Groq
import streamlit as st
import urllib.parse

GEMINI_KEY = st.secrets.get("GEMINI_API_KEY", "")
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None
def tafuta_vyanzo_mtandaoni(mada):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(f"{mada} KNEC KICD syllabus documentation example", max_results=4))
        if not results:
            return ""
        return "\n".join([f"- {r.get('title', '')}: {r.get('body', '')}" for r in results])
    except Exception:
        return ""

def ask_google_gemini(prompt_text):
    # HATUA 1: Tafuta habari halisi mtandaoni
    vyanzo = tafuta_vyanzo_mtandaoni(prompt_text[:120])

    # HATUA 2: AI ya 1 (DeepSeek / Llama kwenye Groq) inafikiri na kuandika rasimu ya kina
    rasimu_ya_kwanza = ""
    try:
        groq_c = Groq(api_key=st.secrets["GROQ_API_KEY"])
        avail = [
            m.id for m in groq_c.models.list().data
            if "whisper" not in m.id.lower() and "guard" not in m.id.lower()
        ]
        m_id = next((m for m in avail if "deepseek" in m.lower()), 
               next((m for m in avail if "llama-3.3" in m.lower() or "70b" in m.lower()), avail[0]))
        
        r = groq_c.chat.completions.create(
            model=m_id,
            messages=[
                {"role": "system", "content": "Fikiri kwa kina hatua kwa hatua. Andika maelezo marefu, ya kitaalamu, yenye mifano, code, na majedwali kamili."},
                {"role": "user", "content": f"Vyanzo:\n{vyanzo}\n\nKazi:\n{prompt_text}"}
            ],
            temperature=0.3,
            max_tokens=4000
        )
        rasimu_ya_kwanza = r.choices[0].message.content
    except Exception:
        rasimu_ya_kwanza = ""

    # HATUA 3: AI ya 2 (Google Gemini) inachukua fikra za DeepSeek/Llama + Vyanzo, inaboresha na kutoa jibu la mwisho
    if gemini_client:
        prompt_ya_umoja = f"""Wewe ni Mkuu wa Jopo la AI (Google Gemini + DeepSeek) katika AI Brain School.
Unganisha vyanzo vya mtandaoni na uchambuzi wa AI mwenzako hapa chini ili kutoa jibu bora, refu, na lililokamilika zaidi kwa mwanafunzi au mwalimu wa Kenya (CBC / KNEC):

VYANZO VYA MTANDAONI:
{vyanzo}

UCHAMBUZI WA AI YA KWANZA (DEEPSEEK/LLAMA):
{rasimu_ya_kwanza}

SWALI LA AWALI LA MTUMIAJI:
{prompt_text}

MAELEKEZO:
- **SHERIA KUU YA LUGHA (STRICT LANGUAGE RULE):** Tambua lugha aliyotumia mtumiaji kwenye SWALI LA AWALI (mfano: Kiingereza, Kiswahili, Kifaransa, Kiarabu, n.k.) na **JIBU LOTE KWA LUGHA HIYO HIYO PEKEE**. Kama ameuliza kwa Kiingereza, jibu 100% kwa Kiingereza kizuri. Kama ameuliza kwa Kiswahili, jibu 100% kwa Kiswahili sanifu cha kitaaluma cha Kenya/KICD (mfano: 'Majani' sio 'mabegu', 'Malengo' sio 'malipi'). Kama ameomba lugha maalumu (mfano: "Explain in French"), tumia lugha hiyo.
- Kama ni Project (mfano Computer Project au Science Fair), toa **Documentation Kamili** (Title, Problem Statement, Objectives, System Design/Tables, Code/Formulas, User Manual, na Conclusion).
- Kama ni Lesson Plan, Scheme of Work, au Mtihani, panga kwa majedwali na sehemu zote za KICD/KNEC.
- Boresha makosa yoyote, pangilia kwa vichwa vizuri, na uandike kwa ufasaha mkubwa."""
        for m_name in ["gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                resp = gemini_client.models.generate_content(
                    model=m_name,
                    contents=prompt_ya_umoja
                )
                if resp and resp.text:
                    return resp.text
            except Exception:
                continue

    return rasimu_ya_kwanza if rasimu_ya_kwanza else "⚠️ Samahani, jaribu tena baada ya sekunde chache."
    if gemini_client:
        for m_name in ["gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                resp = gemini_client.models.generate_content(
                    model=m_name,
                    contents=prompt_text
                )
                if resp and resp.text:
                    return resp.text
            except Exception:
                continue
    try:
        groq_c = Groq(api_key=st.secrets["GROQ_API_KEY"])
        avail = [
            m.id for m in groq_c.models.list().data
            if "whisper" not in m.id.lower() and "guard" not in m.id.lower()
        ]
        m_id = next((m for m in avail if "llama" in m.lower() or "gpt" in m.lower()), avail[0])
        r = groq_c.chat.completions.create(
            model=m_id,
            messages=[{"role": "user", "content": prompt_text}],
            temperature=0.3,
            max_tokens=2000
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"⚠️ Hitilafu ya AI: {e}"
def get_neon_conn():
    if not HAS_PG:
        return None
try:
    import psycopg2
    HAS_PG = True
except ImportError:
    HAS_PG = False

def get_neon_conn():
    if not HAS_PG:
        return None
    db_url = st.secrets.get("DATABASE_URL") or st.secrets.get("DATABASE_URL_POOLED")
    if not db_url:
        return None
    try:
        return psycopg2.connect(db_url)
    except Exception:
        return None
NEON_ONLINE = get_neon_conn() is not None
# =====================================
# 1. PAGE CONFIGURATION & BACKGROUND
# =====================================
st.set_page_config(page_title="AI Brain School", page_icon="🎓", layout="wide")

def get_base64_img(img_path):
    if os.path.exists(img_path):
        with open(img_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""
bg_b64 = get_base64_img("image_9fe46bc5.jpg")
page_bg_img = f'''
<style>
/* MAIN BACKGROUND WITH AI SCHOOL IMAGE */
[data-testid="stAppViewContainer"] {{
    background-image: linear-gradient(rgba(9, 21, 43, 0.40), rgba(15, 35, 70, 0.50)), url("data:image/jpeg;base64,{bg_b64}");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    font-family: 'Segoe UI', sans-serif;
}}
/* HEADER */
[data-testid="stHeader"] {{
    background: rgba(9, 21, 43, 0.65);
    backdrop-filter: blur(8px);
}}
/* SIDEBAR BUTTON */
[data-testid="collapsedControl"] {{
    color: #FFFFFF !important;
    background-color: #2563EB !important;
    border-radius: 10px !important;
    border: 1px solid #38BDF8 !important;
}}
/* MAIN CONTENT CARD (Kioo chepesi ili picha ya nyuma ionekane wazi) */
[data-testid="stMainBlockContainer"] {{
    background: rgba(9, 21, 43, 0.35);
    backdrop-filter: blur(4px);
    border: 1px solid rgba(96, 165, 250, 0.45);
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.45);
    border-radius: 22px;
    padding: 2rem;
    margin-top: 1rem;
    color: #F8FAFC;
}}
/* SIDEBAR */
[data-testid="stSidebar"] {{
    background: rgba(8, 18, 36, 0.90);
    border-right: 1px solid rgba(96, 165, 250, 0.25);
}}
/* HEADINGS */
h1 {{
    background: linear-gradient(90deg, #60A5FA, #34D399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 900 !important;
}}
h2, h3 {{
    color: #93C5FD !important;
    font-weight: 700 !important;
}}
/* NORMAL TEXT */
p, label, .stMarkdown {{
    color: #FFFFFF !important;
    text-shadow: 1px 1px 3px rgba(0, 0, 0, 0.8);
}}
/* INPUT BOXES & SELECT BOXES */
input, textarea, div[data-baseweb="select"] > div {{
    background-color: #FFFFFF !important;
    color: #0F172A !important;
    border-radius: 12px !important;
    border: 2px solid #38BDF8 !important;
    font-weight: 500 !important;
}}
/* FILE UPLOADER FIX */
[data-testid="stFileUploader"] section {{
    background-color: rgba(255, 255, 255, 0.95) !important;
    border-radius: 12px !important;
    border: 2px dashed #38BDF8 !important;
}}
[data-testid="stFileUploader"] section span, 
[data-testid="stFileUploader"] section small {{
    color: #0F172A !important;
    text-shadow: none !important;
}}
[data-testid="stFileUploader"] section button {{
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border: none !important;
    font-weight: bold !important;
}}
/* ALL BUTTONS */
.stButton > button, [data-testid="stFormSubmitButton"] > button {{
    background: linear-gradient(90deg, #2563EB 0%, #06B6D4 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 14px !important;
    font-weight: 800 !important;
    font-size: 1.05rem !important;
    padding: 0.75rem 1.5rem !important;
    box-shadow: 0 4px 15px rgba(6, 182, 212, 0.4) !important;
    transition: all 0.3s ease !important;
}}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{
    background: linear-gradient(90deg, #1D4ED8 0%, #0891B2 100%) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(6, 182, 212, 0.6) !important;
}}
/* ALERTS / INFO BOXES */
[data-testid="stAlert"] {{
    background-color: #E0F2FE !important;
    border: 2px solid #38BDF8 !important;
    border-radius: 14px !important;
}}
[data-testid="stAlert"] p {{
    color: #0F172A !important;
    font-weight: 700 !important;
    text-shadow: none !important;
}}
/* CHAT MESSAGES */
[data-testid="stChatMessage"] {{
    background: rgba(15, 35, 70, 0.65) !important;
    border: 1px solid rgba(147, 197, 253, 0.35) !important;
    border-radius: 16px !important;
    padding: 12px !important;
    margin-bottom: 10px !important;
}}
/* TABS */
button[data-baseweb="tab"] {{
    color: #FFFFFF !important;
    font-weight: 700 !important;
}}
button[data-baseweb="tab"][aria-selected="true"] {{
    color: #38BDF8 !important;
    border-bottom-color: #38BDF8 !important;
}}
/* WELCOME BANNER CARD */
.welcome-card {{
    background: linear-gradient(90deg, rgba(37, 99, 235, 0.45) 0%, rgba(6, 182, 212, 0.35) 100%);
    border: 1px solid rgba(56, 189, 248, 0.50);
    border-radius: 18px;
    padding: 18px 22px;
    margin-bottom: 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}}
/* CHAT INPUT BOX FIX */
[data-testid="stChatInput"] {{
    background-color: rgba(15, 35, 70, 0.90) !important;
    border: 2px solid #38BDF8 !important;
    border-radius: 16px !important;
}}
[data-testid="stChatInput"] textarea {{
    color: #0F172A !important;
    background-color: #FFFFFF !important;
}}
/* MOBILE FRIENDLY */
@media (max-width: 768px) {{
    [data-testid="stMainBlockContainer"] {{
        padding: 1rem;
        border-radius: 14px;
    }}
    h1 {{
        font-size: 1.75rem !important;
    }}
}}
</style>
'''
st.markdown(page_bg_img, unsafe_allow_html=True)
# =====================================
# 2. DATABASE SETUP
# =====================================
def init_db():
    conn = sqlite3.connect('somaplay_database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, role TEXT, profile_pic TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS chat_history (username TEXT, role TEXT, content TEXT, image_url TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS student_grades (student_name TEXT, subject TEXT, score REAL, total REAL, teacher_name TEXT, date TEXT)''')
    conn.commit()
    conn.close()
def get_user(username):
    conn = sqlite3.connect('somaplay_database.db')
    c = conn.cursor()
    c.execute("SELECT role, profile_pic FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()
    return row
def save_user(username, role, profile_pic):
    conn = sqlite3.connect('somaplay_database.db')
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO users (username, role, profile_pic) VALUES (?, ?, ?)", (username, role, profile_pic))
    conn.commit()
    conn.close()
def save_message(username, role, content, image_url=None):
    conn = sqlite3.connect('somaplay_database.db')
    c = conn.cursor()
    c.execute("INSERT INTO chat_history (username, role, content, image_url) VALUES (?, ?, ?, ?)", (username, role, content, image_url))
    conn.commit()
    conn.close()
def load_history(username):
    conn = sqlite3.connect('somaplay_database.db')
    c = conn.cursor()
    c.execute("SELECT role, content, image_url FROM chat_history WHERE username=?", (username,))
    rows = c.fetchall()
    conn.close()
    return [{"role": row[0], "content": row[1]} for row in rows]
def save_grade(student_name, subject, score, total, teacher_name):
    conn = sqlite3.connect('somaplay_database.db')
    c = conn.cursor()
    date_today = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("INSERT INTO student_grades (student_name, subject, score, total, teacher_name, date) VALUES (?, ?, ?, ?, ?, ?)", (student_name, subject, score, total, teacher_name, date_today))
    conn.commit()
    conn.close()
def get_grades(teacher_name):
    conn = sqlite3.connect('somaplay_database.db')
    c = conn.cursor()
    c.execute("SELECT student_name, subject, score, total, date FROM student_grades WHERE teacher_name=? ORDER BY date DESC", (teacher_name,))
    rows = c.fetchall()
    conn.close()
    return rows
init_db()
# =====================================
# 3. SESSION STATE
# =====================================
if "logged_in" not in st.session_state: st.session_state.logged_in = False
if "user_name" not in st.session_state: st.session_state.user_name = ""
if "user_role" not in st.session_state: st.session_state.user_role = ""
if "user_pic" not in st.session_state: st.session_state.user_pic = None
if "messages" not in st.session_state: st.session_state.messages = []
if "last_audio_hash" not in st.session_state: st.session_state.last_audio_hash = None
# =====================================
# 4. DASHBOARD / LOGIN PAGE
# =====================================
if not st.session_state.logged_in:
    st.image("image_838d0f71.jpg", use_container_width=True)
    st.title("🎓 Karibu AI Brain School")
    st.subheader("🌍 The Global & Kenyan School Operating System")
    with st.form("login_form"):
        input_name = st.text_input("Jina lako kamili / Your Full Name:", placeholder="Mfano: Levis Wafula")
        input_role = st.selectbox("Wewe ni nani? / Who are you?", 
            ["Mwanafunzi (Student)", "Mwalimu (Teacher)", "Mkuu wa Shule (Principal)", "Mzazi (Parent)", "Mfanyakazi (Staff)"])
        input_photo = st.file_uploader("Weka Picha yako (Hiari) / Upload Photo (Optional)", type=["jpg", "jpeg", "png"])        
        submit_button = st.form_submit_button("🚀 Ingia Sasa / Login Now", use_container_width=True)
        if submit_button:
            if input_name.strip() == "":
                st.error("Tafadhali weka jina lako kwanza!")
            else:
                existing_user = get_user(input_name)
                if existing_user:
                    saved_role, saved_pic = existing_user
                    st.session_state.user_role = saved_role
                    st.session_state.user_pic = saved_pic
                    st.success(f"Karibu tena {input_name}! Umeingia kama {saved_role}.")
                else:
                    st.session_state.user_role = input_role
                    pic_path = None
                    if input_photo:
                        os.makedirs("profile_pics", exist_ok=True)
                        pic_path = f"profile_pics/{input_name.replace(' ', '_')}.png"
                        with open(pic_path, "wb") as f:
                            f.write(input_photo.getbuffer())
                        st.session_state.user_pic = pic_path
                    else:
                        st.session_state.user_pic = None
                    save_user(input_name, input_role, pic_path)
                st.session_state.logged_in = True
                st.session_state.user_name = input_name
                st.session_state.messages = load_history(input_name)
                st.rerun()
    st.stop()
    st.markdown("### ⚡ Hali ya Mfumo")
    s1, s2 = st.columns(2)
    s1.success("🟢 Groq AI") if groq_api_key else s1.error("🔴 Groq AI")
    s2.success("🟢 Neon DB") if NEON_ONLINE else s2.warning("🟡 Local DB")

# =====================================
# 5. MAIN APP (BAADA YA KUINGIA)
# =====================================
st.markdown(f"""
<div class="welcome-card">
    <div>
        <h2 style="margin:0; color:#FFFFFF !important;">🎓 AI Brain School</h2>
        <p style="margin:4px 0 0 0; color:#7DD3FC !important; font-size:1.05rem;">
            Karibu, <b>{st.session_state.user_name}</b> • <i>{st.session_state.user_role}</i>
        </p>
    </div>
</div>
""", unsafe_allow_html=True)
with st.sidebar:
    # 1. Picha ya Profile
    if st.session_state.user_pic and os.path.exists(st.session_state.user_pic):
        st.image(st.session_state.user_pic, width=120, caption="Profile Yako")
    else:
        st.info("👤 Hakuna picha ya profile.")
    # 2. Jina na Cheo
    st.write(f"👤 **{st.session_state.user_name}**")
    st.write(f"🏷️ *{st.session_state.user_role}*")
    # 3. Jina la Shule & Logo ya Shule (Kwa ajili ya PDF Rasmi)
    school_name = st.text_input("🏫 Jina la Shule / Chuo:", value="AI Brain School", placeholder="Mfano: St. James Model Academy")
    school_logo = st.file_uploader("🛡️ Logo ya Shule (Si lazima):", type=["png", "jpg", "jpeg"], key="school_logo_up")
    if school_logo is not None:
        st.image(school_logo, width=80, caption="Logo ya Shule")

    # 4. API Key (Salama kutoka Streamlit Secrets)
    try:
        groq_api_key = st.secrets["GROQ_API_KEY"]
    except Exception:
        st.error("⚠️ API Key haijapatikana. Tafadhali wasiliana na msanidi programu.")
        st.stop()

    # 5. Kitufe cha Kutoka
    if st.button("🚪 Toka (Logout)", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.messages = [] 
        st.rerun()
    st.divider()
    curriculum = st.selectbox("Mtaala / Curriculum:", [
        "🇰🇪 Kenya (CBC / CBET / KNEC)",
        "🇺🇬 Uganda (NCDC)",
        "🇹🇿 Tanzania (NECTA)",
        "🇷🇼 Rwanda (REB / CBC)",
        "🇳🇬 Nigeria (NERDC / WAEC)",
        "🇿🇦 South Africa (CAPS / Matric)",
        "🇨🇳 China (National Curriculum / Gaokao)",
        "🇮🇳 India (CBSE / NCERT)",
        "🇬🇧 UK National Curriculum",
        "🇺🇸 US / Common Core Standard",
        "🌍 International (Cambridge IGCSE / IB)",
        "🎓 Global University / General"
    ])
    levels_by_curriculum = {
        "🇰🇪 Kenya (CBC / CBET / KNEC)": [
            "Pre-Primary (PP1 - PP2)", "Lower Primary (Grade 1 - 3)", "Upper Primary (Grade 4 - 6)", 
            "Junior Secondary (Grade 7 - 9)", "Senior Secondary (Grade 10 - 12)", 
            "TVET / CDACC", "College / University"
        ],
        "🇺🇬 Uganda (NCDC)": [
            "Nursery / Pre-Primary", "Lower Primary (P1 - P3)", "Upper Primary (P4 - P7)", 
            "O-Level Secondary (S1 - S4)", "A-Level Secondary (S5 - S6)", 
            "BTVET / Technical Institute", "University / Tertiary"
        ],
        "🇹🇿 Tanzania (NECTA)": [
            "Chekechea (Pre-Primary)", "Shule ya Msingi (Darasa la 1 - 7)", 
            "Sekondari O-Level (Form 1 - 4)", "Sekondari A-Level (Form 5 - 6)", 
            "VETA / Vyuo vya Kati", "Chuo Kikuu (University)"
        ],
        "🇷🇼 Rwanda (REB / CBC)": [
            "Pre-Primary (Nursery)", "Primary School (P1 - P6)", 
            "Ordinary Level (S1 - S3)", "Advanced Level (S4 - S6)", 
            "TVET / Polytechnic", "University"
        ],
        "🇳🇬 Nigeria (NERDC / WAEC)": [
            "Nursery / Kindergarten", "Primary School (Primary 1 - 6)", 
            "Junior Secondary (JSS 1 - 3)", "Senior Secondary / WAEC (SS 1 - 3)", 
            "Polytechnic / College of Education", "University"
        ],
        "🇿🇦 South Africa (CAPS / Matric)": [
            "Foundation Phase (Grade R - 3)", "Intermediate Phase (Grade 4 - 6)", 
            "Senior Phase (Grade 7 - 9)", "FET / Matric (Grade 10 - 12)", 
            "TVET College", "University"
        ],
        "🇨🇳 China (National Curriculum / Gaokao)": [
            "Kindergarten (You'eryuan)", "Primary School (Xiaoxue Grades 1 - 6)", 
            "Junior Middle School (Chuzhong Grades 7 - 9)", "Senior High / Gaokao (Gaozhong Grades 10 - 12)", 
            "Vocational College", "University (Daxue)"
        ],
        "🇮🇳 India (CBSE / NCERT)": [
            "Foundational / Primary (Class 1 - 5)", "Middle Stage (Class 6 - 8)", 
            "Secondary (Class 9 - 10)", "Senior Secondary (Class 11 - 12)", 
            "Polytechnic / ITI", "University / College"
        ],
        "🇬🇧 UK National Curriculum": [
            "Early Years (EYFS)", "Key Stage 1 (Year 1 - 2)", "Key Stage 2 (Year 3 - 6)", 
            "Key Stage 3 (Year 7 - 9)", "Key Stage 4 / GCSE (Year 10 - 11)", 
            "Key Stage 5 / A-Levels (Year 12 - 13)", "UK FE College / University"
        ],
        "🇺🇸 US / Common Core Standard": [
            "Kindergarten (K)", "Elementary School (Grades 1 - 5)", "Middle School (Grades 6 - 8)", 
            "High School (Grades 9 - 12)", "Community College / Vocational", "University / Undergraduate"
        ],
        "🌍 International (Cambridge IGCSE / IB)": [
            "Cambridge Primary / PYP", "Cambridge Lower Secondary / MYP", 
            "Cambridge IGCSE (Years 10 - 11)", "Cambridge AS & A-Level / IB Diploma", 
            "International University"
        ],
        "🎓 Global University / General": [
            "Certificate / Diploma", "Undergraduate (Bachelor's)", 
            "Postgraduate (Master's / PhD)", "Professional / Vocational Training"
        ]
    }
    level = st.selectbox("Ngazi ya Elimu / Class Level:", levels_by_curriculum[curriculum])

    language = st.selectbox("Lugha / Language:", [
        "English","Kiswahili","🤟 Sign Language (KSL / ASL)", 
        "Chinese (中文)", "French (Français)", "Spanish (Español)", 
        "Arabic (العربية)", "Hindi (हिन्दी)", "Portuguese (Português)", 
        "German (Deutsch)", "Japanese (日本語)", "Kinyarwanda", 
        "Zulu (isiZulu)", "Hausa", "Yoruba"
    ])
    teaching_style = st.selectbox("Mtindo wa Kufundisha / Teaching Style:", [
        "Kawaida (Normal Chat)",
        "Mwalimu wa Hatua kwa Hatua (Step-by-Step Tutor)",
        "Kirafiki (Friend Mode)",
        "🤟 Lugha ya Alama (Sign Language - KSL / ASL)"
    ])
    st.divider()
    if st.button("🗑️ Clear Chat Screen", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
# KADI 4 ZA TAKWIMU ZA HARAKA
col_a, col_b, col_c, col_d = st.columns(4)
col_a.metric("🌍 Mtaala", curriculum)
col_b.metric("📚 Ngazi", level)
col_c.metric("🗣️ Lugha", language)
col_d.metric("🧠 Mtindo", teaching_style)
# =====================================
# 6. GROQ AI CONFIGURATION & SCHOOL-WIDE INTELLIGENCE
# =====================================
MODEL_NAME = "openai/gpt-oss-120b"
if not groq_api_key:
    st.warning("⚠️ Tafadhali weka Groq API Key yako kwenye Sidebar.")
    st.stop()
groq_client = Groq(api_key=groq_api_key)
def get_tts_lang(lang_name):
    mapping = {
        "English": "en", "Kiswahili": "sw", "🤟 Sign Language (KSL / ASL)": "en",
        "French (Français)": "fr", "Chinese (中文)": "zh-CN", "Spanish (Español)": "es", 
        "Arabic (العربية)": "ar", "German (Deutsch)": "de", "Japanese (日本語)": "ja", 
        "Portuguese (Português)": "pt", "Hindi (हिन्दी)": "hi", "Kinyarwanda": "rw",
        "Zulu (isiZulu)": "zu", "Hausa": "ha", "Yoruba": "yo"
    }
    return mapping.get(lang_name, "en")
def get_sr_lang(lang_name):
    mapping = {
        "English": "en-US", "Kiswahili": "sw-KE", "🤟 Sign Language (KSL / ASL)": "en-US",
        "French (Français)": "fr-FR", "Chinese (中文)": "zh-CN", "Spanish (Español)": "es-ES", 
        "Arabic (العربية)": "ar-SA", "German (Deutsch)": "de-DE", "Japanese (日本語)": "ja-JP", 
        "Portuguese (Português)": "pt-PT", "Hindi (हिन्दी)": "hi-IN", "Kinyarwanda": "rw-RW",
        "Zulu (isiZulu)": "zu-ZA", "Hausa": "ha-NG", "Yoruba": "yo-NG"
    }
    return mapping.get(lang_name, "en-US")
def pata_system_prompt(role, level, language, style, curriculum="🇰🇪 Kenya (CBC / CBET / KNEC)"):
    level_instructions = {
        "Pre-Primary (PP1 - PP2)": "Mtumiaji ni mtoto mdogo sana. Tumia maneno rahisi sana, mifano ya vitu vya kuchezea. Jibu kwa sentensi moja au mbili fupi. Tumia emojis nyingi.",
        "Lower Primary (Grade 1 - 3)": "Mtumiaji ni mwanafunzi mdogo. Tumia lugha rahisi sana, mifano ya nyumbani. Weka majibu mafupi.",
        "Upper Primary (Grade 4 - 6)": "Mtumiaji ni mwanafunzi wa darasa la juu la msingi. Tumia lugha nzuri lakini rahisi, na mifano halisi.",
        "Junior Secondary (Grade 7 - 9)": "Mtumiaji ni mwanafunzi wa JSS. Mpe maelezo ya kina kiasi, na changamoto kidogo za kufikiri.",
        "Senior Secondary (Grade 10 - 12)": "Mtumiaji ni mwanafunzi wa sekondari. Mpe majibu ya kina, yenye mifano ya kitaalamu.",
        "TVET / CDACC": "Mtumiaji ni mwanafunzi wa TVET. Fokus kwenye ujuzi wa vitendo (practical skills).",
        "TVET / Vocational": "Mtumiaji ni mwanafunzi wa TVET. Fokus kwenye ujuzi wa vitendo (practical skills).",
        "College / University": "Mtumiaji ni mwanafunzi wa chuo. Mpe majibu ya kitaaluma, yenye kina, na uchambuzi wa hali ya juu."
    }
    target_lang = "English (paired with Kenyan Sign Language - KSL & ASL visual sign guides)" if "Sign Language" in language else language
    base = f"Wewe ni 'AI Brain School', mfumo mahiri wa AI unaoendesha shule nzima chini ya mtaala wa {curriculum}. Jibu kwa lugha ya {target_lang} PEKEE. Ngazi ni {level}. {level_instructions.get(level, '')} Toa majibu ya vitendo, yenye kueleweka, na yenye huruma."
    if "Lugha ya Alama" in style or "Sign Language" in language:
        base += """
        MUHIMU SANA — MWONGOZO WA LUGHA YA ALAMA (DEAF / HARD-OF-HEARING INCLUSIVE SUPPORT — KSL & ASL):
        1. Tumia sentensi fupi, safi, na zinazoonekana wazi (Visual-friendly formatting) kwa kutumia nukta (bullet points) na emoji zinazoonyesha vitendo.
        2. Kwa kila dhana au neno muhimu la somo, weka sehemu maalum inayoitwa **🤟 Mwongozo wa Ishara (Sign Language Guide - KSL/ASL)** inayoeleza:
           - **Muundo wa Mkono (Handshape):** Jinsi vidole vinavyokunjwa au kunyooshwa.
           - **Mahali (Location):** Wapi pa kuweka mkono (mfano: kichwani, kifuani, mbele ya uso).
           - **Mwendo & Uso (Movement & Facial Expression):** Jinsi mkono unavyosogea na ishara ya uso.
        3. Onyesha pia **Mpangilio wa KSL/ASL (Sign Gloss)** kwa herufi kubwa (mfano: SCHOOL + GO + LEARN) ili mwanafunzi kiziwi aelewe haraka.
        4. Epuka aya ndefu zenye maneno magumu; fundisha kwa picha ya maneno na hatua fupi fupi.
        """
    elif style == "Mwalimu wa Hatua kwa Hatua (Step-by-Step Tutor)":
        base += """
        KANUNI ZAKO ZA UFUNDISHAJI:
        1. Mwanafunzi akisema haelewi, USIMPE jibu la mwisho papo hapo.
        2. Vunja somo kwenye hatua ndogo (Hatua 1, Hatua 2, n.k.).
        3. Mfundishe hatua moja, kisha umuulize: "Je, umeelewa hapa?" Kabla ya kuendelea.
        4. Ukimaliza, mpe maswali 2 au 3 tu ya kujaribu. Mwambie asubiri akijibu, ndio utamsahihishia.
        """
    elif style == "Kirafiki (Friend Mode)":
        base += " Wewe ni rafiki mzuri sana. Zungumza kwa upole, utani kidogo, na hisia kama mtu halisi. Anza kwa kumsalimia na umuulize anajisikiaje."
    if "Mwanafunzi" in role:
        return f"{base} WEWE NI MWALIMU WAKE. Msaidie kuelewa masomo, kujiandaa na mitihani, na kumpa moyo asikate tamaa."
    elif "Mwalimu" in role:
        return f"{base} WEWE NI MSAIDIZI WA MWALIMU. Msaidie kutengeneza Notes, Mitihani, kupanga ratiba, na kuchambua alama za wanafunzi."
    elif "Mkuu" in role:
        return f"{base} WEWE NI MSHAURI WA MKUU WA SHULE. Msaidie kuandika barua, kupanga bajeti, kutatua changamoto za uongozi, na kuandaa mikakati."
    elif "Mzazi" in role:
        return f"{base} WEWE NI MSHAURI WA MZAZI. Msaidie kuelewa jinsi ya kumsaidia mtoto nyumbani, na kushirikiana na shule."
    else:
        return f"{base} WEWE NI MSAIDIZI WA MFANYAKAZI WA SHULE. Msaidie kuandika ripoti za utawala, orodha ya vifaa (inventory), na kurahisisha kazi zake."
def tafuta_picha(query):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.images(query, max_results=1))
            if results: return results[0]["image"]
    except: return None
    return None
# =====================================
# 7. TABS
# =====================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "💬 Chat & Learn", 
    "⚡ AI Automation", 
    "🧠 Shule Solution Hub", 
    "👨‍👩‍👧 Parent & Career Hub", 
    "📊 Grading & Analysis"
])
with tab1:
# =====================================
# 📸 SAHIHISHA HOMEWORK / REVISION KWA PICHA
# =====================================
    with st.expander("📸 Piga Picha au Pakia Kazi (Homework / Revision) Ili Isahihishwe", expanded=False):
        st.caption("Piga picha daftari lako au karatasi ya maswali—AI itakagua majibu yako, itakurekebisha ulipokosea, na kukupa maelezo hatua kwa hatua.")
        njia_picha = st.radio("Chagua njia ya kuweka picha:", ["📁 Chagua Picha (Gallery)", "📷 Piga Picha Sasa (Camera)"], horizontal=True)
        hw_image = None
        if njia_picha == "📁 Chagua Picha (Gallery)":
            hw_image = st.file_uploader("Pakia picha ya homework au revision:", type=["jpg", "jpeg", "png"], key="hw_upload")
        else:
            hw_image = st.camera_input("Elekeza kamera kwenye kazi yako na upige picha:", key="hw_cam")
        maelezo_ziada = st.text_input("Maelezo ya ziada (Si lazima — mfano: 'Kagua majibu yangu' au 'Nisaidie swali la 2'):", key="hw_note")
        if hw_image is not None:
            st.image(hw_image, caption="Picha ya Kazi Yako", width=280)
            if st.button("🔍 Sahihisha & Nifundishe Kazi Hii", use_container_width=True, key="btn_grade_hw"):
                with st.spinner("Mwalimu wa AI anakagua kazi yako kwa makini..."):
                    try:
                        import re
                        img_bytes = hw_image.getvalue()
                        img_b64 = base64.b64encode(img_bytes).decode("utf-8")
                        mime_type = hw_image.type if hasattr(hw_image, "type") and hw_image.type else "image/jpeg"

                        vision_prompt = f"""
                        Wewe ni mwalimu mwenye huruma, subira, na ujuzi wa hali ya juu unayefundisha mtaala wa {curriculum} kwa ngazi ya {level}.
                        Jibu lote kwa lugha ya {language} kwa kutumia maneno mepesi yanayolingana na umri na darasa la mwanafunzi huyu ({level}).

                        Kagua picha hii ya kazi ya mwanafunzi (homework au revision) na ufuate hatua hizi:
                        1. **Tambua Maswali na Majaribio ya Mwanafunzi:** Angalia kama mwanafunzi ameandika majibu au mahesabu yake kwenye karatasi.
                        2. **Kama Amejaribu Kujibu:**
                           - Kwa maswali aliyopatia: Mpe pongezi (✅) na uthibitishe kwa ufupi kwa nini yuko sahihi.
                           - Kwa maswali aliyokosea: Usimkatishe tamaa (❌). Mwambie kwa upole: *"Hili swali haujalipatia vizuri kwa sababu..."* na umwonyeshe mahali alipokosea. Kisha mpe **Jibu Sahihi** na umweleze hatua kwa hatua **kwa nini hilo ndilo jibu sahihi**.
                        3. **Kama Hajajaribu (Maswali Matupu):** Mfundishe na umtatulie hatua kwa hatua kulingana na kiwango chake cha {level}, ukieleza sababu ya kila hatua.
                        
                        Maelezo ya ziada kutoka kwa mwanafunzi: {maelezo_ziada if maelezo_ziada else "Kagua kazi yote iliyoonekana kwenye picha."}
                        """
                        client = Groq(api_key=groq_api_key)
                        vision_resp = client.chat.completions.create(
                            model="qwen/qwen3.8-27b",
                            messages=[
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": vision_prompt},
                                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{img_b64}"}}
                                    ]
                                }
                            ],
                            temperature=0.4,
                            max_tokens=2048
                        )
                        jibu_picha = vision_resp.choices[0].message.content
                        jibu_picha = re.sub(r"<think>.*?</think>", "", jibu_picha, flags=re.DOTALL).strip()

                        swali_text = f"📸 [Nimetuma picha ya Homework/Revision] {maelezo_ziada}"
                        st.session_state.messages.append({"role": "user", "content": swali_text})
                        st.session_state.messages.append({"role": "assistant", "content": jibu_picha})
                        st.rerun()
                    except Exception as e:
                        st.error(f"Hitilafu imetokea wakati wa kusoma picha: {e}")
   # =====================================
    # 🧠 KUMBUKUMBU YA KUDUMU YA MWANAFUNZI (LONG-TERM STUDY MEMORY)
    # =====================================
    def init_study_memory():
        conn = sqlite3.connect("school_brain.db")
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS study_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                last_topic TEXT,
                last_date TEXT
            )
        """)
        conn.commit()
        conn.close()

    def save_study_topic(u_name, topic_text):
        conn = sqlite3.connect("school_brain.db")
        c = conn.cursor()
        c.execute("INSERT INTO study_memory (user_name, last_topic, last_date) VALUES (?, ?, ?)", (u_name, topic_text[:120], str(datetime.date.today())))
        conn.commit()
        conn.close()

    def get_last_study_topic(u_name):
        conn = sqlite3.connect("school_brain.db")
        c = conn.cursor()
        c.execute("SELECT last_topic, last_date FROM study_memory WHERE user_name = ? ORDER BY id DESC LIMIT 1", (u_name,))
        row = c.fetchone()
        conn.close()
        return row

    init_study_memory()
    last_mem = get_last_study_topic(st.session_state.user_name)

    # Kama mwanafunzi amerudi na bado hajaanza chat ya leo, AI inamkaribisha kwa kukumbuka somo la mwisho!
    if len(st.session_state.messages) == 0:
        if last_mem:
            prev_topic, prev_date = last_mem
            welcome_memory_msg = (
                f"👋 Karibu tena, **{st.session_state.user_name}**! Nikusaidieje leo?\n\n"
                f"📅 Mara ya mwisho ({prev_date}) tuliongelea kuhusu: **{prev_topic}**.\n"
                f"Ningependa tufanye **review fupi** ili tukumbuke tulichosoma ndipo tuingie kwenye topic ya leo. **Uko tayari?** 😊"
            )
            st.session_state.messages.append({"role": "assistant", "content": welcome_memory_msg})
        else:
            st.markdown("#### ✨ Anza kwa kubonyeza hapa au andika swali lako chini:")
            q1, q2, q3 = st.columns(3)
            if q1.button("📚 Nisaidie Homework", use_container_width=True):
                st.session_state.quick_prompt = "Nisaidie kufanya homework yangu hatua kwa hatua."
            if q2.button("📝 Maswali ya Mazoezi", use_container_width=True):
                st.session_state.quick_prompt = f"Nipe maswali 3 ya mazoezi kulingana na mtaala wa {curriculum} ngazi ya {level}, kisha unipe majibu na maelezo."
            if q3.button("💡 Nifundishe Mada Mpya", use_container_width=True):
                st.session_state.quick_prompt = f"Nifundishe mada moja muhimu katika mtaala wa {curriculum} kwa ngazi ya {level} kwa lugha rahisi."

    # Kitufe cha haraka cha kuomba Homework ya maswali 3 wakati wowote
    if len(st.session_state.messages) > 0:
        hw_col1, hw_col2 = st.columns(2)
        if hw_col1.button("📝 Nipe Maswali 3 ya Homework Sasa", use_container_width=True):
            st.session_state.quick_prompt = "Nimemaliza kusoma sehemu hii. Nipe maswali 3 ya homework nijaribu, kisha unisahihishie nikijibu!"
        if hw_col2.button("🔄 Sijaelewa — Nipe Mfano Rahisi", use_container_width=True):
            st.session_state.quick_prompt = "Sijaelewa vizuri sehemu hii. Tafadhali nirudie kwa kunipa mfano mwingine rahisi wa maisha ya kawaida mpaka nielewe!"

    # Onyesha historia ya mazungumzo
    for idx, msg in enumerate(st.session_state.messages):
        if isinstance(msg["content"], str):
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    if st.button("🔊 Sikiliza Jibu (Audio)", key=f"tts_{idx}"):
                        try:
                            lang_code = get_tts_lang(language)
                            clean_text = msg["content"].replace("*", "").replace("#", "")[:1500]
                            tts = gTTS(text=clean_text, lang=lang_code)
                            fp = io.BytesIO()
                            tts.write_to_fp(fp)
                            st.audio(fp.getvalue(), format="audio/mp3")
                        except Exception:
                            st.warning("Sauti haikupatikana kwa jibu hili.")

    # Pokea swali kutoka kwa mtumiaji au kitufe cha haraka
    user_input = st.chat_input("Andika jibu lako, somo la leo, au swali hapa...")
    if "quick_prompt" in st.session_state and st.session_state.quick_prompt:
        user_input = st.session_state.quick_prompt
        st.session_state.quick_prompt = None

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        # Hifadhi mada anayosoma kwenye kumbukumbu ya kudumu ikiwa anaanzisha mada mpya
        if len(user_input.split()) >= 2 and "ndio" not in user_input.lower() and "yes" not in user_input.lower():
            save_study_topic(st.session_state.user_name, user_input)

        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Mwalimu wa AI anafikiria..."):
                try:
                    prev_context = f"Mada ya mwisho aliyosoma mwanafunzi huyu ({st.session_state.user_name}) ilikuwa: '{last_mem[0]}' tarehe {last_mem[1]}." if last_mem else ""
                    adaptive_tutor_rules = f"""
                    {prev_context}
                    MFUMO WAKO WA KUFUNDISHA (ADAPTIVE TUTOR LOOP):
                    1. **Review Kwanza:** Kama mwanafunzi amekubali kufanya review ya mada iliyopita ('{last_mem[0] if last_mem else ""}'), muulize maswali 2 mafupi ya kukumbuka mada hiyo kwanza, msahihishe akijibu, ndipo uanze topic ya leo.
                    2. **Kufundisha Topic ya Leo & Kurudia kwa Mifano:** Fundisha hatua kwa hatua kulingana na muda na kasi ya mwanafunzi. Akisema hajaelewa, USIENDELEE mbele—rudia sehemu hiyo kwa kumpa mfano mpya na rahisi mpaka aelewe.
                    3. **Homework ya Maswali 3 & Usahihishaji:** Akimaliza sehemu ya somo au akiomba homework, mpe **maswali 3 pekee** ya kujaribu, subiri ajibu, kisha umsahihishe kila swali kwa upole na umweleze kwa nini alipatia au alikosea!
                    """
                    system_prompt = pata_system_prompt(st.session_state.user_role, level, language, teaching_style, curriculum) + "\n" + adaptive_tutor_rules
                    api_messages = [{"role": "system", "content": system_prompt}]
                    for m in st.session_state.messages[-12:]:
                        if isinstance(m["content"], str):
                            api_messages.append({"role": m["role"], "content": m["content"]})

                    response = groq_client.chat.completions.create(
                        model=MODEL_NAME,
                        messages=api_messages,
                        temperature=0.5,
                        max_tokens=2048
                    )
                    reply = response.choices[0].message.content
                    st.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                    st.balloons()
                    st.rerun()
                except Exception as e:
                    st.error(f"Groq API Error: {e}")
# -------------------------------------
# TAB 2: AI AUTOMATION, PRACTICALS & VIDEO LAB
# -------------------------------------
def tengeneza_pdf_rasmi(shule, exam_title, mtu_jina, mtu_cheo, curr_text, lvl_text, body_text, logo_file=None):
    from fpdf import FPDF
    import re
    import tempfile
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    # Kichwa Rasmi cha Shule (Header Banner)
    pdf.set_fill_color(15, 35, 70)
    pdf.rect(0, 0, 210, 34, "F")
    # Bandika Logo ya Shule Kama Imepakiwa
    if logo_file is not None:
        try:
            suffix = ".png" if "png" in logo_file.type.lower() else ".jpg"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(logo_file.getvalue())
                tmp_path = tmp.name
            pdf.image(tmp_path, x=12, y=5, w=24, h=24)
            os.remove(tmp_path)
        except Exception:
            pass
        st.subheader("🌐 Matokeo ya Google (Notes, Vitabu & Mitihani)")
        google_url = f"https://google.com{doc['topic'].replace(' ', '+')}+{level.replace(' ', '+')}+notes+past+papers+pdf"
        st.markdown(f"👉 **[Fungua Utafutaji wa Moja kwa Moja Kwenye Google]({google_url})**")

        try:
            with DDGS() as ddgs:
                web_res = list(ddgs.text(f"{doc['topic']} {level} {curriculum.split('(')[0]} notes past papers pdf", max_results=5))
            for item in web_res:
                if item.get("href"):
                    st.markdown(f"- 📄 **[{item['title']}]({item['href']})** — {item['body'][:120]}...")
        except Exception:
            pass
            
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_y(6)
    clean_shule = shule.upper().encode("latin-1", "ignore").decode("latin-1").strip()
    pdf.cell(0, 8, clean_shule if clean_shule else "AI BRAIN SCHOOL", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 11)
    clean_exam = exam_title.upper().encode("latin-1", "ignore").decode("latin-1").strip()
    pdf.cell(0, 6, clean_exam, ln=True, align="C")
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, "Generated via AI Brain School | https://streamlit.app", ln=True, align="C")
    # Taarifa za Mwanafunzi/Mwalimu, Darasa, na Tarehe
    pdf.set_y(39)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 10)
    role_label = "Student Name" if "Mwanafunzi" in mtu_cheo else "Prepared By"
    clean_person = f"{role_label}: {mtu_jina}    |    Level: {lvl_text}    |    Date: {datetime.date.today()}".encode("latin-1", "ignore").decode("latin-1")
    pdf.cell(0, 6, clean_person, ln=True)
    clean_curr = f"Curriculum: {curr_text}".encode("latin-1", "ignore").decode("latin-1")
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 5, clean_curr, ln=True)
    if "Mwanafunzi" in mtu_cheo:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 7, "Marks / Score: ________ / ________      Teacher's Signature: ________________", ln=True)
    pdf.ln(2)
    pdf.set_draw_color(37, 99, 235)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)
    # Maudhui ya Kazi
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 11)
    clean_body = re.sub(r"[#*`]", "", body_text)
    clean_body = clean_body.encode("latin-1", "ignore").decode("latin-1")
    pdf.multi_cell(0, 6.5, clean_body)
    return bytes(pdf.output())

with tab2:
    st.header("⚡ AI Automation, Practicals & All Subjects Lab")
    st.caption(f"Shule: **{school_name}** • Mtaala: **{curriculum}** • Ngazi: **{level}**")
    task = st.selectbox("Chagua Zana / Select Tool:", [
        "🔬 Practical / Lab Experiment + Video Guide (Vitendo - Biology, Chem, Physics, ICT...)",
        "📚 Somo Kamili / Full Subject Mastery + Video (Masomo Yote)",
        "📋 Lesson Plan / Session Plan (Mpangilio wa Somo)",
        "📅 Schemes of Work / Course Outline (Mpangilio wa Muhula)",
        "📊 Assessment Rubric / Marking Scheme",
        "📝 Tengeneza Mtihani / Quiz & Exams", 
        "🎓 Research / Project Proposal Guide (TVET & University)",
        "✉️ Andaa Barua / Official School Letter", 
        "🕒 Tengeneza Ratiba / Timetable", 
        "🎤 Andaa Hotuba / Speech Writing"
    ])
    topic = st.text_input(
        "Weka Somo, Practical, Unit, au Mada:", 
        placeholder="Mfano: Biology Food Tests Practical, Osmosis in Potatoes, Chemistry Titration, au ICT Networking..."
    )  
    if st.button("🚀 Tengeneza Sasa / Generate Now", use_container_width=True):
        if topic.strip():
            with st.spinner("AI inaandaa somo, hatua za vitendo, na video za mafunzo..."):
                try:
                    sign_addon = ""
                    if "Sign Language" in language or "Lugha ya Alama" in teaching_style:
                        sign_addon = (
                            " ALSO include clear Kenyan/American Sign Language (KSL/ASL) visual handshape, location, and movement guides "
                            "for key scientific/subject terms so Deaf and hard-of-hearing learners understand completely."
                        )
                    if "Practical" in task:
                        auto_prompt = (
                            f"Act as a senior Science, ICT, and TVET Laboratory Instructor for '{curriculum}' at '{level}' level. "
                            f"Create a complete, easy-to-follow Step-by-Step Practical Guide for '{topic}'. "
                            f"Include: 1) Aim/Objective, 2) Apparatus & Reagents/Tools Needed, 3) Safety Precautions, "
                            f"4) Detailed Step-by-Step Procedure tailored to {level} students, 5) Expected Observations & Results Table, "
                            f"and 6) Conclusion & Exam Questions. Reply strictly in {language}.{sign_addon}"
                        )
                    elif "Somo Kamili" in task:
                        auto_prompt = (
                            f"Act as an expert Master Teacher for '{curriculum}' at '{level}' level. "
                            f"Teach the topic '{topic}' thoroughly from start to finish until both student and teacher understand completely. "
                            f"Include simple definitions, real-life examples, step-by-step worked examples, summary notes, and 5 practice questions with answers. "
                            f"Reply strictly in {language}.{sign_addon}"
                        )
                    else:
                        auto_prompt = (
                            f"Act as a senior international and Kenyan Curriculum Developer (KICD, TVET-CDACC, IGCSE, IB, and University Professor). "
                            f"Generate a detailed, official '{task}' for '{topic}' at '{school_name}' strictly following the '{curriculum}' curriculum standards "
                            f"for the '{level}' level. "
                            f"If '{curriculum}' is Kenya CBC/CBET, include Strand, Sub-strand, Specific Learning Outcomes, Key Inquiry Questions, Core Competencies, and Values. "
                            f"If '{curriculum}' is International (IGCSE/IB), US, UK, NECTA, or NCDC, follow that exact curriculum's official structure. "
                            f"Reply strictly in {language}.{sign_addon}"
                        )
                    response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": auto_prompt}])
                    output_text = response.choices[0].message.content
                    st.session_state.last_auto_doc = {
                        "task": task,
                        "topic": topic,
                        "text": output_text
                    }
                except Exception as e:
                    st.error(f"Hitilafu: {e}")
        else:
            st.warning("⚠️ Tafadhali weka Somo, Practical, au maelezo kwanza.")           
    if "last_auto_doc" in st.session_state and st.session_state.last_auto_doc:
        doc = st.session_state.last_auto_doc
        st.success("✅ Kazi Imekamilika!")
        # TUNAONDOA TAGS ZA HTML ILI ZISIHARIBU MUONEKANO
        clean_text = doc["text"].replace("</div>", "").replace("<div>", "").replace("<table>", "").replace("</table>", "").replace("<tr>", "").replace("</tr>", "").replace("<td>", "").replace("</td>", "").replace("<th>", "").replace("</th>", "").replace("<tbody>", "").replace("</tbody>", "")
        
        st.markdown(f"""
        <div style="background: rgba(30, 58, 138, 0.45); border: 1px solid #38BDF8; border-radius: 16px; padding: 18px; margin: 12px 0;">
        {clean_text}
        </div>
        """, unsafe_allow_html=True)
        # 🎥 VIDEO ZA PRACTICALS NA MASOMO (STEP-BY-STEP)
        if "Practical" in doc["task"] or "Somo Kamili" in doc["task"]:
            st.subheader("🎥 Video za Mafunzo ya Vitendo (Watch Step-by-Step)")
            try:
                with DDGS() as ddgs:
                    q_type = "practical lab experiment" if "Practical" in doc["task"] else "lesson tutorial"
                    video_query = f"{doc['topic']} {level} {q_type}"
                    vid_results = list(ddgs.videos(video_query, max_results=3))
                if vid_results:
                    for v in vid_results:
                        v_title = v.get("title", "Video ya Mafunzo")
                        v_url = v.get("content", v.get("href", ""))
                        if v_url:
                            st.markdown(f"▶️ **[{v_title}]({v_url})**")
                            if "youtube.com" in v_url or "youtu.be" in v_url:
                                try:
                                    st.video(v_url)
                                except Exception:
                                    pass
                else:
                    st.info(f"Tafuta video kwenye YouTube: {doc['topic']} {level}")
            except Exception:
                st.info("Tumia mwongozo wa hatua kwa hatua hapo juu kufanya jaribio hili.")
        custom_doc_title = st.text_input("✏️ Hariri Kichwa cha Mtihani / Practical / Hati (Kwa ajili ya PDF):", value=doc["topic"])
        dl1, dl2 = st.columns(2)
        with dl1:
            # HAPA TUNAMTAKA ATENGENEZE PDF AKITUMIA CLEAN_TEXT BILA TAGS
            pdf_bytes = tengeneza_pdf_rasmi(
                school_name, 
                custom_doc_title, 
                st.session_state.user_name, 
                st.session_state.user_role, 
                curriculum, 
                level, 
                clean_text, 
                logo_file=school_logo
            )
            st.download_button(
                "📄 Pakua PDF Rasmi (Printable PDF)",
                data=pdf_bytes,
                file_name=f"{school_name.replace(' ', '_')}_{custom_doc_title.replace(' ', '_')[:25]}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
 # -------------------------------------
# TAB 3: SHULE SOLUTION HUB & AI VOICE SECRETARY
# -------------------------------------
def init_meetings_db():
    conn = sqlite3.connect("school_meetings.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT,
            user_role TEXT,
            school_name TEXT,
            meeting_title TEXT,
            meeting_date TEXT,
            raw_transcript TEXT,
            structured_notes TEXT
        )
    """)
    conn.commit()
    conn.close()

init_meetings_db()

with tab3:
    st.header("🧠 Shule Solution Hub & 🎙️ AI Voice Secretary")
    st.caption(f"Shule: **{school_name}** • Mtumiaji: **{st.session_state.user_name}** ({st.session_state.user_role})")

    hub_mode = st.radio(
        "Chagua Huduma:",
        [
            "🎙️ AI Voice & Meeting Assistant (Sauti, Vikao & Minutes)",
            "🧠 Mshauri wa Changamoto za Shule & Wanafunzi (Ongea au Andika)"
        ],
        horizontal=True
    )

    if "AI Voice" in hub_mode:
        st.subheader("🎙️ Msaidizi wa Sauti na Vikao vya Shule Nzima")
        st.info("💡 **Jinsi inavyofanya kazi:** Ongea mipango ya kikao chako cha kesho au rekodi mazungumzo ya kikao—AI itasikiliza, itapanga ajenda/majukumu ya kila mtu, na kuhifadhi kumbukumbu kwenye mfumo!")

        voice_task = st.selectbox("Chagua Aina ya Kazi ya Sauti:", [
            "📅 Maandalizi ya Kikao / Mpango wa Kazi (Pre-Meeting Voice Planner)",
            "📝 Sikiliza Kikao & Andika Minutes + Majukumu ya Kila Mtu (Live Meeting Recorder)",
            "📋 Ripoti ya Darasa, Somo, au Vifaa kwa Sauti (Teacher / Staff Voice Note)"
        ])

        m_title = st.text_input(
            "Kichwa cha Kikao / Kazi:",
            placeholder="Mfano: Kikao cha Wazazi Grade 7 (Kesho Saa 4) au Staff Meeting"
        )
        m_date = st.date_input("Tarehe ya Kikao:", value=datetime.date.today())

        consent_ok = st.checkbox(
            "✅ Ninathibitisha kuwa nimepata ruhusa ya washiriki kurekodi na kuchambua mazungumzo haya.",
            value=True
        )

        audio_source = st.radio("Njia ya Kuweka Sauti:", ["🎤 Rekodi Sauti Moja kwa Moja (Mic)", "📁 Pakia Faili la Sauti (Audio File)"], horizontal=True)
        recorded_audio = None
        if "Rekodi" in audio_source:
            recorded_audio = st.audio_input("Gusa kitufe chekundu kuanza kuongea, kisha gusa tena ukimaliza:")
        else:
            recorded_audio = st.file_uploader("Pakia faili la sauti (.wav, .mp3, .m4a, .ogg):", type=["wav", "mp3", "m4a", "ogg"], key="voice_up")

        if recorded_audio is not None:
            st.audio(recorded_audio)
            if st.button("✨ Sikiliza, Panga & Hifadhi Kumbukumbu", use_container_width=True, key="btn_process_voice"):
                if not consent_ok:
                    st.warning("⚠️ Tafadhali weka tiki kuthibitisha ruhusa ya kurekodi kwanza.")
                elif not m_title.strip():
                    st.warning("⚠️ Tafadhali andika Kichwa cha Kikao au Kazi kwanza.")
                else:
                    with st.spinner("🎧 AI inasikiliza mazungumzo yako na kupanga taarifa zote..."):
                        try:
                            audio_bytes = recorded_audio.getvalue()
                            file_ext = recorded_audio.name if hasattr(recorded_audio, "name") and recorded_audio.name else "meeting_audio.wav"
                            transcription = groq_client.audio.transcriptions.create(
                                file=(file_ext, audio_bytes),
                                model="whisper-large-v3-turbo",
                                response_format="text"
                            )
                            transcript_text = str(transcription).strip()

                            if "Maandalizi" in voice_task:
                                organize_prompt = f"""
                                Wewe ni Katibu Mkuu wa AI (AI Executive School Secretary) wa shule ya '{school_name}'.
                                Mtumiaji ni '{st.session_state.user_name}' ({st.session_state.user_role}).
                                Amesema maneno haya kuandaa kikao/mpango wa '{m_title}' cha tarehe {m_date}:
                                "{transcript_text}"

                                Panga maelezo haya vizuri na kwa mpangilio wa kitaalamu katika lugha ya {language}:
                                1. **Kichwa na Lengo Kuu la Kikao**
                                2. **Ajenda Zilizopangwa (Agenda Items)**
                                3. **Mambo Muhimu ya Kuzingatia (Key Talking Points)**
                                4. **Maandalizi Yanayohitajika Kabla ya Kikao (Pre-Meeting Checklist)**
                                """
                            elif "Minutes" in voice_task:
                                organize_prompt = f"""
                                Wewe ni Katibu Mkuu wa AI (AI Meeting Minutes Secretary) wa shule ya '{school_name}'.
                                Umepewa ruhusa ya kusikiliza mazungumzo ya kikao cha '{m_title}' (Tarehe: {m_date}) kinachoongozwa na '{st.session_state.user_name}' ({st.session_state.user_role}).
                                Haya ndiyo mazungumzo yaliyosikika:
                                "{transcript_text}"

                                Chambuana na upange **MINUTES RASMI ZA KIKAO** katika lugha ya {language}:
                                1. **Muhtasari wa Kikao (Executive Summary)**
                                2. **Mambo Muhimu Yaliyojadiliwa (Key Discussion Points)**
                                3. **Maamuzi Yaliyofikiwa (Resolutions / Decisions Made)**
                                4. **Mgawanyo wa Majukumu (Action Items by Person):** Taja jina la kila mtu aliyetajwa kwenye mazungumzo, kazi aliyopewa, na muda wa kukamilisha.
                                """
                            else:
                                organize_prompt = f"""
                                Wewe ni Msaidizi Mahiri wa Shule ya '{school_name}' kwa '{st.session_state.user_name}' ({st.session_state.user_role}).
                                Sikiliza ujumbe huu wa sauti kuhusu '{m_title}' (Tarehe: {m_date}):
                                "{transcript_text}"

                                Panga taarifa hii kuwa **Ripoti / Mpango Rasmi** ulio wazi, wenye vichwa vya habari, nukta muhimu, na hatua zinazofuata katika lugha ya {language}.
                                """

                            resp = groq_client.chat.completions.create(
                                model=MODEL_NAME,
                                messages=[{"role": "user", "content": organize_prompt}]
                            )
                            organized_notes = resp.choices[0].message.content

                            conn = sqlite3.connect("school_meetings.db")
                            c = conn.cursor()
                            c.execute(
                                "INSERT INTO meetings (user_name, user_role, school_name, meeting_title, meeting_date, raw_transcript, structured_notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (st.session_state.user_name, st.session_state.user_role, school_name, m_title, str(m_date), transcript_text, organized_notes)
                            )
                            conn.commit()
                            conn.close()
                            st.session_state.active_meeting = {
                                "title": m_title,
                                "date": str(m_date),
                                "transcript": transcript_text,
                                "notes": organized_notes
                            }
                            st.success("✅ Mazungumzo yamesikilizwa, yamepangwa vizuri, na yamehifadhiwa kwenye kumbukumbu za shule!")
                        except Exception as e:
                            st.error(f"Hitilafu wakati wa kusikiliza sauti: {e}")

        if "active_meeting" in st.session_state and st.session_state.active_meeting:
            am = st.session_state.active_meeting
            st.markdown(f"### 📋 {am['title']} ({am['date']})")
            with st.expander("🗣️ Tazama Maneno Halisi Yaliyosikika (Raw Transcript)", expanded=False):
                st.write(am["transcript"])
            st.markdown(f"""
            <div style="background: rgba(30, 58, 138, 0.50); border: 1px solid #38BDF8; border-radius: 16px; padding: 18px; margin: 12px 0;">
            {am["notes"]}
            </div>
            """, unsafe_allow_html=True)
            try:
                m_pdf = tengeneza_pdf_rasmi(
                    school_name,
                    f"MEETING / VOICE RECORD: {am['title']}",
                    st.session_state.user_name,
                    st.session_state.user_role,
                    curriculum,
                    level,
                    am["notes"],
                    logo_file=school_logo
                )
                st.download_button(
                    "📄 Pakua Minutes / Mpango Kama PDF Rasmi",
                    data=m_pdf,
                    file_name=f"{school_name.replace(' ', '_')}_{am['title'].replace(' ', '_')[:25]}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception:
                st.download_button("📥 Pakua Kumbukumbu (.txt)", data=am["notes"], file_name="Meeting_Notes.txt", use_container_width=True)
        st.divider()
        st.subheader("📂 Kumbukumbu za Vikao & Mipango Iliyohifadhiwa (Saved Meetings)")
        conn = sqlite3.connect("school_meetings.db")
        c = conn.cursor()
        # -------------------------------------
# TAB 4: PARENT & SMART CAREER/SCHOOL ADVISOR HUB
# -------------------------------------
with tab4:
    st.header("👨‍👩‍👧 Parent & 🎓 Smart Career & School Advisor")
    st.caption(f"Shule: **{school_name}** • Mtaala: **{curriculum}** • Ngazi: **{level}**")
    col_pc1, col_pc2 = st.columns(2)
    
    with col_pc1:
        st.subheader("📝 Andaa Ripoti ya Mzazi (Ongea au Andika)")
        student_name_input = st.text_input("Jina la Mwanafunzi:", placeholder="Mfano: Amina Juma", key="parent_student_input")
        
        rep_audio = st.audio_input("🎤 Rekodi maelezo ya mwanafunzi kwa sauti (Si lazima):", key="parent_rep_mic")
        spoken_rep = ""
        if rep_audio is not None:
            try:
                with st.spinner("🎧 Inasikiliza maelezo ya mwalimu..."):
                    tr_rep = groq_client.audio.transcriptions.create(
                        file=("report.wav", rep_audio.getvalue()),
                        model="whisper-large-v3-turbo",
                        response_format="text"
                    )
                    spoken_rep = str(tr_rep).strip()
                    st.info(f"🗣️ **Ulichosema:** {spoken_rep}")
            except Exception as e:
                st.warning(f"Sauti haikusomeka: {e}")

        teacher_notes = st.text_area(
            "Maelezo mafupi ya maendeleo:", 
            value=spoken_rep,
            placeholder="Mfano: Ana bidii kwenye Sayansi, anahitaji mazoezi zaidi ya Kiingereza...",
            height=110
        )
        if st.button("📄 Andaa Ripoti Rasmi ya Mzazi", use_container_width=True):
            if student_name_input.strip() and teacher_notes.strip():
                with st.spinner("AI inaandaa ripoti rasmi ya mzazi..."):
                    try:
                        report_prompt = f"""
                        Wewe ni Mwalimu Mkuu / Mwalimu wa Darasa katika shule ya '{school_name}'.
                        Andika barua/ripoti rasmi, yenye heshima na upendo kwa mzazi/mlezi wa mwanafunzi '{student_name_input}' ({level}, mtaala wa {curriculum}).
                        Maelezo ya maendeleo yake: '{teacher_notes}'.
                        Panga ripoti vizuri (Maendeleo ya Masomo, Tabia & Vipaji, Maeneo ya Kuboresha, na Ushauri kwa Mzazi).
                        Jibu kwa lugha ya {language}.
                        """
                        response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": report_prompt}])
                        rep_text = response.choices[0].message.content
                        st.session_state.last_parent_report = {
                            "student": student_name_input,
                            "text": rep_text
                        }
                    except Exception as e:
                        st.error(f"Hitilafu: {e}")
            else:
                st.warning("⚠️ Tafadhali jaza jina la mwanafunzi na maelezo.")

        if "last_parent_report" in st.session_state and st.session_state.last_parent_report:
            pr = st.session_state.last_parent_report
            st.success("✅ Ripoti Imekamilika!")
            st.markdown(f"""
            <div style="background: rgba(30, 58, 138, 0.45); border: 1px solid #38BDF8; border-radius: 14px; padding: 14px; margin: 10px 0;">
            {pr["text"]}
            </div>
            """, unsafe_allow_html=True)
            try:
                rep_pdf = tengeneza_pdf_rasmi(
                    school_name,
                    f"STUDENT PROGRESS REPORT: {pr['student']}",
                    st.session_state.user_name,
                    st.session_state.user_role,
                    curriculum,
                    level,
                    pr["text"],
                    logo_file=school_logo
                )
                st.download_button(
                    "📄 Pakua Ripoti ya Mzazi (PDF)",
                    data=rep_pdf,
                    file_name=f"Ripoti_{pr['student'].replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception:
                st.download_button("📥 Pakua Ripoti (.txt)", data=pr["text"], file_name=f"Ripoti_{pr['student']}.txt", use_container_width=True)
                
    with col_pc2:
        st.subheader("🎓 Ushauri wa Taaluma, Shule, Ada & Mawasiliano")
        st.caption("Ongea au andika vipaji vyako, bajeti ya familia, na eneo—AI itakupa kazi bora, alama zinazohitajika, shule/vyuo bora, ada zake, na mawasiliano!")

        car_audio = st.audio_input("🎤 Bonyeza hapa uongee kuhusu unachopenda na ndoto zako:", key="career_mic")
        spoken_career = ""
        if car_audio is not None:
            try:
                with st.spinner("🎧 Mshauri wa AI anasikiliza ndoto na vipaji vyako..."):
                    tr_car = groq_client.audio.transcriptions.create(
                        file=("career.wav", car_audio.getvalue()),
                        model="whisper-large-v3-turbo",
                        response_format="text"
                    )
                    spoken_career = str(tr_car).strip()
                    st.info(f"🗣️ **Ulichosema:** {spoken_career}")
            except Exception as e:
                st.warning(f"Sauti haikusomeka: {e}")

        interests = st.text_area(
            "Unachopenda, Vipaji, au Masomo Unayofanya Vizuri:", 
            value=spoken_career,
            placeholder="Mfano: Napenda kompyuta, hesabu, umeme, au kutibu wagonjwa...",
            height=95
        )

        student_location = st.text_input(
            "📍 Nchi / Mji / Kaunti Unayoishi:",
            placeholder="Mfano: Nairobi Kenya, Nakuru, Kampala, Lagos, au Dar es Salaam"
        )

        budget_level = st.selectbox(
            "💰 Uwezo wa Kifedha / Bajeti ya Ada (Family Background):",
            [
                "Serikali / Ada Nafuu (Public School / Government TVET / University + HELB)",
                "Ufadhili wa Masomo (Scholarships / Bursaries / Wings to Fly / Elimu)",
                "Ada ya Kati (Affordable Private School / College)",
                "Shule / Vyuo vya Kimataifa (High-End / International Institutions)"
            ]
        )

        if st.button("🌟 Tafuta Taaluma, Alama, Shule & Ada Kwenye Google", use_container_width=True):
            if interests.strip():
                with st.spinner("🔍 AI inatafuta shule bora, ada, namba za mawasiliano na alama kwenye Google..."):
                    try:
                        # 1. Tafuta taarifa halisi za shule/vyuo, ada, na mawasiliano kwenye Google/Web
                        loc_text = student_location.strip() if student_location.strip() else curriculum
                        web_context = ""
                        search_links = []
                        try:
                            with DDGS() as ddgs:
                                q1 = f"best schools colleges universities for {interests} in {loc_text} fees structure contact phone"
                                q2 = f"{loc_text} {interests} school college reviews accreditation admission requirements"
                                res1 = list(ddgs.text(q1, max_results=4))
                                res2 = list(ddgs.text(q2, max_results=3))
                                for r in res1 + res2:
                                    title = r.get("title", "")
                                    snippet = r.get("body", "")
                                    href = r.get("href", "")
                                    web_context += f"- {title}: {snippet} (Link: {href})\n"
                                    if href and title:
                                        search_links.append((title, href))
                        except Exception:
                            web_context = "Live web search results were limited; rely on verified official educational knowledge and clearly guide the user on how to contact the institutions directly."

                        career_prompt = f"""
                        Wewe ni Mshauri Mkuu wa Taaluma, Udahili (Admissions), na Elimu katika '{school_name}'.
                        Mwanafunzi yupo ngazi ya '{level}' chini ya mtaala wa '{curriculum}'.
                        Anapenda / ana vipaji hivi: '{interests}'.
                        Eneo analoishi: '{loc_text}'.
                        Uwezo wa kifedha wa familia (Background): '{budget_level}'.

                        Matokeo ya utafutaji wa mtandaoni (Google/Web Search Data):
                        {web_context}

                        Mpe mwongozo kamili, wa kweli, na ulio wazi katika lugha ya {language} ukiwa na sehemu hizi 6:
                        1. **Taaluma 3 Bora Zinazomfaa & Kwa Nini (Recommended Careers & Why):** Eleza taaluma zinazomfaa kulingana na vipaji vyake na njia ya mtaala (Pathway).
                        2. **Alama / Daraja Analopaswa Kupata (Required Grades & Cutoff Points):** Taja alama kamili za kufaulu (mfano KCSE grade, points, au IGCSE/TVET requirements) ili kujiunga na taaluma hizo.
                        3. **Shule / Vyuo Bora Kulingana na Uwezo Wake (Recommended Schools/Colleges by Budget):** Pendekeza taasisi 3 hadi 5 halisi zinazoendana na bajeti ya '{budget_level}' katika eneo la '{loc_text}'.
                        4. **Makadirio ya Ada (Fees Structure):** Onyesha makadirio ya ada kwa mwaka/muhula kulingana na data iliyopatikana (na kama ada kamili haikupatikana mtandaoni, eleza wazi kuwa haijawekwa wazi mtandaoni na umshauri apige simu kuthibitisha).
                        5. **Tathmini ya Ubora wa Shule/Chuo (Is the School Good or Not?):** Mweleze sifa, usajili (mfano KNEC, TVETA, CUE, au usajili wa wizara), na mambo ya kuangalia kujua kama shule ni nzuri.
                        6. **Mawasiliano ya Shule & Hatua za Kufanya Sasa (Contacts & What to Do Next):** Toa namba za simu, barua pepe, au tovuti zilizopatikana kwenye utafutaji wa mtandaoni, na hatua 3 za vitendo za kuanza leo (pamoja na njia za kuomba ufadhili/bursary ikiwa bajeti ni ndogo).
                        """
                        response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": career_prompt}])
                        st.session_state.last_career_advice = response.choices[0].message.content
                        st.session_state.last_career_links = search_links[:5]
                    except Exception as e:
                        st.error(f"Hitilafu: {e}")
            else:
                st.warning("⚠️ Tafadhali ongea au andika unachopenda kwanza.")

        if "last_career_advice" in st.session_state and st.session_state.last_career_advice:
            ca_text = st.session_state.last_career_advice
            st.success("✅ Ushauri wa Taaluma, Shule & Ada Umekamilika!")
            st.markdown(f"""
            <div style="background: rgba(30, 58, 138, 0.45); border: 1px solid #38BDF8; border-radius: 14px; padding: 14px; margin: 10px 0;">
            {ca_text}
            </div>
            """, unsafe_allow_html=True)

            if "last_career_links" in st.session_state and st.session_state.last_career_links:
                with st.expander("🌐 Vyanzo & Tovuti za Shule/Vyuo Kwenye Google", expanded=True):
                    for l_title, l_url in st.session_state.last_career_links:
                        st.markdown(f"🔗 **[{l_title}]({l_url})**")

            try:
                ca_pdf = tengeneza_pdf_rasmi(
                    school_name,
                    "CAREER, SCHOOL SELECTION & FEES GUIDANCE REPORT",
                    st.session_state.user_name,
                    st.session_state.user_role,
                    curriculum,
                    level,
                    ca_text,
                    logo_file=school_logo
                )
                st.download_button(
                    "📄 Pakua Ripoti ya Taaluma & Shule (PDF)",
                    data=ca_pdf,
                    file_name=f"Career_Schools_{st.session_state.user_name.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception:
                st.download_button("📥 Pakua Ushauri (.txt)", data=ca_text, file_name="Career_Guidance.txt", use_container_width=True)
# -------------------------------------
# TAB 5: UNIVERSAL MULTI-CURRICULUM MARKSHEET (7 TO 15+ SUBJECTS) & SCHOOL VAULT
# -------------------------------------
import json

def init_universal_erp_db():
    conn = sqlite3.connect("school_brain.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS universal_marksheet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school_name TEXT,
            school_pin TEXT,
            curriculum TEXT,
            level TEXT,
            class_name TEXT,
            exam_term TEXT,
            student_name TEXT,
            subjects_json TEXT,
            num_subjects INTEGER,
            total_marks REAL,
            max_possible REAL,
            average_pct REAL,
            mean_grade TEXT,
            recorded_by TEXT,
            date_added TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS school_fees_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school_name TEXT,
            school_pin TEXT,
            class_name TEXT,
            student_name TEXT,
            term_name TEXT,
            fee_structure REAL,
            amount_paid REAL,
            balance REAL,
            recorded_by TEXT,
            last_updated TEXT
        )
    """)
    conn.commit()
    conn.close()

init_universal_erp_db()

def pata_daraja_universal(score, curr, lvl):
    # 1. UNIVERSITY / COLLEGE GRADING (GLOBAL & KENYA)
    if "University" in lvl or "College" in lvl or "Undergraduate" in lvl or "Postgraduate" in lvl:
        if score >= 70: return "A (First Class / GPA 4.0)"
        elif score >= 60: return "B (Second Upper / GPA 3.3)"
        elif score >= 50: return "C (Second Lower / GPA 2.7)"
        elif score >= 40: return "D (Pass / GPA 2.0)"
        else: return "E/F (Supplementary / Fail)"

    # 2. TVET / CDACC / VOCATIONAL GRADING
    if "TVET" in lvl or "CDACC" in lvl or "VETA" in lvl or "Vocational" in lvl or "Polytechnic" in lvl:
        if score >= 80: return "Distinction (Mastery)"
        elif score >= 65: return "Credit (Proficient)"
        elif score >= 50: return "Pass (Competent)"
        else: return "NYC (Not Yet Competent)"

    # 3. KENYA CBC (PP1 - GRADE 9) vs SENIOR SECONDARY (GRADE 10 - 12)
    if "Kenya" in curr:
        if "Senior Secondary" in lvl:
            if score >= 80: return "A"
            elif score >= 75: return "A-"
            elif score >= 70: return "B+"
            elif score >= 65: return "B"
            elif score >= 60: return "B-"
            elif score >= 55: return "C+"
            elif score >= 50: return "C"
            elif score >= 45: return "C-"
            elif score >= 40: return "D+"
            elif score >= 35: return "D"
            elif score >= 30: return "D-"
            else: return "E"
        else:
            if score >= 80: return "EE (Exceeding)"
            elif score >= 60: return "ME (Meeting)"
            elif score >= 40: return "AE (Approaching)"
            else: return "BE (Below)"

    # 4. UK / CAMBRIDGE IGCSE / IB
    if "UK" in curr or "IGCSE" in curr:
        if score >= 90: return "A*"
        elif score >= 80: return "A"
        elif score >= 70: return "B"
        elif score >= 60: return "C"
        elif score >= 50: return "D"
        elif score >= 40: return "E"
        else: return "U"

    # 5. NIGERIA (WAEC / NERDC)
    if "Nigeria" in curr:
        if score >= 75: return "A1"
        elif score >= 70: return "B2"
        elif score >= 65: return "B3"
        elif score >= 60: return "C4"
        elif score >= 55: return "C5"
        elif score >= 50: return "C6"
        elif score >= 45: return "D7"
        elif score >= 40: return "E8"
        else: return "F9"

    # 6. US / CHINA / INDIA
    if "US" in curr or "China" in curr or "India" in curr:
        if score >= 90: return "A+ (4.0)"
        elif score >= 80: return "A (3.7)"
        elif score >= 70: return "B (3.0)"
        elif score >= 60: return "C (2.0)"
        elif score >= 50: return "D (1.0)"
        else: return "F (0.0)"

    # 7. UGANDA / TANZANIA / RWANDA / SOUTH AFRICA / GENERAL
    if score >= 75: return "A (Distinction)"
    elif score >= 65: return "B (Credit)"
    elif score >= 50: return "C (Pass)"
    elif score >= 35: return "D (Subsidiary)"
    else: return "F (Fail)"

def mapendekezo_masomo_kwa_ngazi(lvl):
    if "Pre-Primary" in lvl or "Nursery" in lvl or "Kindergarten" in lvl:
        return ["Language Activities", "Mathematical Activities", "Environmental Activities", "Psychomotor & Creative", "Religious Education", "Kiswahili / Local Lang", "Digital Literacy"]
    elif "Primary" in lvl or "Junior Secondary" in lvl:
        return ["Mathematics", "English", "Kiswahili", "Integrated Science", "Social Studies", "CRE / IRE", "Creative Arts & Sports", "Agriculture & Nutrition", "Pre-Technical Studies"]
    elif "Senior Secondary" in lvl or "High School" in lvl or "IGCSE" in lvl or "O-Level" in lvl:
        return ["Mathematics", "English", "Kiswahili / Literature", "Biology", "Chemistry", "Physics", "History & Gov", "Geography", "Business Studies", "Computer Studies", "CRE / IRE"]
    elif "TVET" in lvl or "CDACC" in lvl or "Polytechnic" in lvl:
        return ["Core Trade Theory", "Practical Workshop 1", "Practical Workshop 2", "ICT & Digital Skills", "Entrepreneurship", "Communication Skills", "Engineering / Applied Maths", "Industrial Attachment"]
    else:
        return ["Unit 101: Core Course I", "Unit 102: Core Course II", "Unit 103: Research Methods", "Unit 104: Applied Lab/Seminar", "Unit 105: Quantitative Analysis", "Unit 106: Ethics & Leadership", "Unit 107: Elective Module"]

with tab5:
    st.header("📊 Universal School & University Marksheet + 💰 Secure Vault")
    st.caption(f"Shule/Chuo: **{school_name}** • Mtaala: **{curriculum}** • Ngazi: **{level}**")

    # ULINZI WA SHULE (SCHOOL SECURITY PIN ISOLATION)
    school_pin = st.text_input(
        "🔐 Nambari ya Siri ya Shule/Chuo (School Security PIN — Inalinda data za shule yako pekee):",
        value="1234",
        type="password",
        help="Weka PIN ya siri ya shule yako ili hakuna shule nyingine inayoweza kuona alama au ada zenu."
    )

    # 1. SEHEMU YA WAZAZI (PARENTS RESULT & FEE VIEWER)
    if "Mzazi" in st.session_state.user_role:
        st.subheader("👨‍👩‍👧 Tazama Matokeo ya Mtoto Wako & Hali ya Ada")
        search_child = st.text_input("Jina Kamili la Mtoto Wako:", placeholder="Mfano: Levis Wafula", key="parent_uni_search")
        if search_child.strip():
            conn = sqlite3.connect("school_brain.db")
            c = conn.cursor()
            c.execute("SELECT class_name, exam_term, student_name, subjects_json, total_marks, max_possible, average_pct, mean_grade, level FROM universal_marksheet WHERE school_name = ? AND school_pin = ? AND LOWER(student_name) LIKE ? ORDER BY id DESC", (school_name, school_pin, f"%{search_child.strip().lower()}%"))
            m_rows = c.fetchall()
            c.execute("SELECT class_name, student_name, term_name, fee_structure, amount_paid, balance, last_updated FROM school_fees_ledger WHERE school_name = ? AND school_pin = ? AND LOWER(student_name) LIKE ? ORDER BY id DESC", (school_name, school_pin, f"%{search_child.strip().lower()}%"))
            f_rows = c.fetchall()
            conn.close()

            if m_rows:
                for r in m_rows:
                    sub_dict = json.loads(r[3])
                    sub_lines = " | ".join([f"**{k}:** {v['score']} ({v['grade']})" for k, v in sub_dict.items()])
                    st.info(f"**{r[2]} ({r[0]} - {r[1]})** | Jumla: **{r[4]}/{r[5]}** | Wastani: **{r[6]}%** | Mean Grade: **{r[7]}**\n\n{sub_lines}")
            if f_rows:
                for fr in f_rows:
                    st.success(f"**{fr[1]} ({fr[0]} - {fr[2]})** — Ada: **Ksh {fr[3]:,.0f}** | Amelipa: **Ksh {fr[4]:,.0f}** | Baki: **Ksh {fr[5]:,.0f}** *(Imesasishwa: {fr[6]})*")
            if not m_rows and not f_rows:
                st.warning("ℹ️ Hakuna taarifa zilizopatikana kwa jina hilo (hakikisha umeweka Jina la Shule na School PIN sahihi).")

    # 2. SEHEMU YA WALIMU, WAHADHIRI, MKUU WA SHULE & BURSAR
    elif st.session_state.user_role in ["Mwalimu (Teacher)", "Mkuu wa Shule (Principal)", "Mfanyakazi / Staff (Bursar / Admin)"]:
        erp_section = st.radio(
            "Chagua Mfumo:",
            [
                "📊 Universal Excel Marksheet (Masomo 7 hadi 15+ — Primary hadi University)",
                "💰 Usimamizi wa Ada & Wanafunzi Wote (Fees & Secure Registry)"
            ],
            horizontal=True
        )

        if "Excel" in erp_section:
            st.subheader(f"📊 Ingiza Alama ({level} — {curriculum})")
            with st.expander("➕ Ingiza Alama za Mwanafunzi (Chagua Idadi ya Masomo / Units: 7 au Zaidi)", expanded=True):
                c_top1, c_top2, c_top3, c_top4 = st.columns(4)
                with c_top1:
                    m_student = st.text_input("Jina la Mwanafunzi:", placeholder="Mfano: Levis Wafula", key="u_stu")
                with c_top2:
                    m_class = st.text_input("Darasa / Kozi / Stream:", value=level, key="u_cls")
                with c_top3:
                    m_term = st.selectbox("Mtihani / Semester:", ["CAT 1", "CAT 2", "Mid-Term", "End-Term Exam", "Semester 1", "Semester 2"], key="u_trm")
                with c_top4:
                    num_subs = st.number_input("Idadi ya Masomo / Units:", min_value=1, max_value=15, value=7, step=1, key="u_num_subs")

                default_subs = mapendekezo_masomo_kwa_ngazi(level)
                entered_subjects = {}

                cols = st.columns(3)
                for i in range(int(num_subs)):
                    col_idx = i % 3
                    def_name = default_subs[i] if i < len(default_subs) else f"Subject / Unit {i+1}"
                    with cols[col_idx]:
                        s_name = st.text_input(f"Somo / Unit {i+1}:", value=def_name, key=f"usn_{i}")
                        s_score = st.number_input(f"Alama ({s_name[:15]}):", min_value=0.0, max_value=100.0, value=70.0, step=1.0, key=f"usv_{i}")
                        s_grade = pata_daraja_universal(s_score, curriculum, level)
                        st.caption(f"Daraja: **{s_grade}**")
                        entered_subjects[s_name.strip() if s_name.strip() else f"Subject {i+1}"] = {
                            "score": s_score,
                            "grade": s_grade
                        }

                if st.button("💾 Hifadhi Kwenye Excel Marksheet & Panga Madaraja", use_container_width=True):
                    if m_student.strip():
                        tot_m = round(sum(v["score"] for v in entered_subjects.values()), 1)
                        max_p = round(len(entered_subjects) * 100.0, 1)
                        avg_p = round((tot_m / max_p) * 100.0, 1) if max_p > 0 else 0.0
                        m_grd = pata_daraja_universal(avg_p, curriculum, level)

                        conn = sqlite3.connect("school_brain.db")
                        c = conn.cursor()
                        c.execute("""
                            INSERT INTO universal_marksheet (
                                school_name, school_pin, curriculum, level, class_name, exam_term, student_name,
                                subjects_json, num_subjects, total_marks, max_possible, average_pct, mean_grade,
                                recorded_by, date_added
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            school_name, school_pin, curriculum, level, m_class.strip(), m_term, m_student.strip(),
                            json.dumps(entered_subjects), len(entered_subjects), tot_m, max_p, avg_p, m_grd,
                            st.session_state.user_name, str(datetime.date.today())
                        ))
                        conn.commit()
                        conn.close()
                        st.success(f"✅ **{m_student}** ({len(entered_subjects)} subjects) amehifadhiwa! Jumla: **{tot_m}/{max_p}** | Wastani: **{avg_p}%** | Mean Grade: **{m_grd}**")
                    else:
                        st.error("⚠️ Tafadhali weka Jina la Mwanafunzi.")

            # ONYESHA JEDWALI KAMA EXCEL (RANKED #1 TO LAST)
            st.divider()
            st.subheader(f"📋 Jedwali la Alama la {school_name} (Excel View — #1 mpaka Mwisho)")
            conn = sqlite3.connect("school_brain.db")
            c = conn.cursor()
            c.execute("SELECT * FROM universal_marksheet WHERE school_name = ? AND school_pin = ? ORDER BY average_pct DESC", (school_name, school_pin))
            u_rows = c.fetchall()
            conn.close()

            if u_rows:
                import pandas as pd
                table_data = []
                for pos, r in enumerate(u_rows, start=1):
                    sub_dict = json.loads(r[8])
                    row_entry = {
                        "Pos": f"#{pos}",
                        "Student Name": r[7],
                        "Level / Class": f"{r[4]} ({r[5]})",
                        "Exam": r[6],
                        "Subjects": r[9],
                        "Total": f"{r[10]}/{r[11]}",
                        "Avg (%)": r[12],
                        "Mean Grade": r[13]
                    }
                    for subj_k, subj_v in sub_dict.items():
                        row_entry[subj_k] = f"{subj_v['score']} ({subj_v['grade']})"
                    table_data.append(row_entry)

                df_marks = pd.DataFrame(table_data).fillna("-")
                st.dataframe(df_marks, use_container_width=True, hide_index=True)

                dl_m1, dl_m2 = st.columns(2)
                with dl_m1:
                    st.download_button(
                        "📥 Pakua Excel Marksheet (.csv)",
                        data=df_marks.to_csv(index=False),
                        file_name=f"{school_name.replace(' ', '_')}_Universal_Marksheet.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                with dl_m2:
                    if st.button("🧠 AI Uchambuzi wa Madaraja, Udhaifu & Maendeleo", use_container_width=True):
                        with st.spinner("AI inachambua jedwali lote la wanafunzi..."):
                            ai_sheet_prompt = f"""
                            Wewe ni Mkuu wa Masomo / Dean wa '{school_name}' ({curriculum} - {level}).
                            Hili ndilo jedwali la matokeo ya wanafunzi:
                            {df_marks.to_string(index=False)}

                            Chambua kwa undani katika lugha ya {language}:
                            1. **Nafasi za Juu (#1 - #3) na Wastani wa Darasa/Kozi.**
                            2. **Udhaifu wa Kila Mwanafunzi:** Taja kila mwanafunzi na masomo/units alizo na alama za chini (mfano: *"Levis ni dhaifu katika Maths, English..."*) na jinsi ya kumsaidia.
                            3. **Ulinganisho wa Mitihani (CAT 1 vs CAT 2 / Semesters):** Kama mwanafunzi ana rekodi zaidi ya moja, onyesha nani amepanda na nani ameshuka ili asaidiwe.
                            """
                            resp = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": ai_sheet_prompt}])
                            st.markdown(resp.choices[0].message.content)
            else:
                st.info("ℹ️ Bado hakuna alama kwenye Excel Marksheet ya shule hii. Ingiza mwanafunzi wako wa kwanza hapo juu!")

        else:
            # =====================================
            # 💰 MFUMO WA ADA YA SHULE & USAJILI WA WANAFUNZI (SECURE ROLE-BASED ACCESS)
            # =====================================
            st.subheader(f"💰 Daftari la Ada & Wanafunzi — {school_name}")
            is_admin_or_bursar = st.session_state.user_role in ["Mkuu wa Shule (Principal)", "Mfanyakazi / Staff (Bursar / Admin)"]

            if is_admin_or_bursar:
                st.success("🔓 **Ruhusa ya Uongozi / Bursar:** Unaona rekodi za ada na idadi ya wanafunzi wa **SHULE/CHUO KIZIMA**.")
                allowed_class = st.text_input("Chuja kwa Darasa/Kozi (au acha wazi kuona SHULE NZIMA):", value="", placeholder="Mfano: Grade 7 East (acha wazi kwa shule nzima)")
            else:
                st.warning("🔒 **Ruhusa ya Mwalimu wa Darasa (Class Teacher):** Unaona rekodi za ada za **DARASA LAKO PEKEE**.")
                allowed_class = st.text_input("Weka Jina la Darasa Lako (Class Teacher):", value=level, key="ct_u_class")

            with st.expander("➕ Rekodi Malipo ya Ada ya Mwanafunzi", expanded=True):
                fc1, fc2, fc3 = st.columns(3)
                with fc1:
                    f_student = st.text_input("Jina la Mwanafunzi:", placeholder="Mfano: Levis Wafula", key="ufee_stu")
                    f_class = st.text_input("Darasa / Kozi:", value=allowed_class if allowed_class else level, disabled=(not is_admin_or_bursar), key="ufee_cls")
                with fc2:
                    f_term = st.selectbox("Muhula / Semester:", ["Term 1", "Term 2", "Term 3", "Semester 1", "Semester 2"], key="ufee_trm")
                    f_structure = st.number_input("Ada ya Shule (Fees Structure):", min_value=0.0, value=25000.0, step=500.0, key="ufee_str")
                with fc3:
                    f_paid = st.number_input("Kiasi Alicholipa (Amount Paid):", min_value=0.0, value=15000.0, step=500.0, key="ufee_pd")
                    f_bal = f_structure - f_paid
                    st.metric("Salio / Baki (Balance):", f"{f_bal:,.0f}")

                if st.button("💾 Hifadhi Malipo ya Ada", use_container_width=True):
                    if f_student.strip() and f_class.strip():
                        conn = sqlite3.connect("school_brain.db")
                        c = conn.cursor()
                        c.execute(
                            "INSERT INTO school_fees_ledger (school_name, school_pin, class_name, student_name, term_name, fee_structure, amount_paid, balance, recorded_by, last_updated) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (school_name, school_pin, f_class.strip(), f_student.strip(), f_term, f_structure, f_paid, f_bal, st.session_state.user_name, str(datetime.date.today()))
                        )
                        conn.commit()
                        conn.close()
                        st.success(f"✅ Malipo ya **{f_student}** ({f_class}) yamehifadhiwa! Amelipa: **{f_paid:,.0f}** | Baki: **{f_bal:,.0f}**")
                    else:
                        st.error("⚠️ Tafadhali jaza jina la mwanafunzi na darasa.")

            conn = sqlite3.connect("school_brain.db")
            c = conn.cursor()
            if is_admin_or_bursar and not allowed_class.strip():
                c.execute("SELECT class_name, student_name, term_name, fee_structure, amount_paid, balance, last_updated FROM school_fees_ledger WHERE school_name = ? AND school_pin = ? ORDER BY id DESC", (school_name, school_pin))
            else:
                target_c = allowed_class.strip() if allowed_class.strip() else level
                c.execute("SELECT class_name, student_name, term_name, fee_structure, amount_paid, balance, last_updated FROM school_fees_ledger WHERE school_name = ? AND school_pin = ? AND LOWER(class_name) = ? ORDER BY id DESC", (school_name, school_pin, target_c.lower()))
            fee_records = c.fetchall()
            conn.close()

            if fee_records:
                import pandas as pd
                total_students = len({r[1].lower() for r in fee_records})
                total_expected = sum(r[3] for r in fee_records)
                total_collected = sum(r[4] for r in fee_records)
                total_balance = sum(r[5] for r in fee_records)

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("👨‍🎓 Jumla ya Wanafunzi", f"{total_students}")
                m2.metric("🏦 Jumla ya Ada", f"{total_expected:,.0f}")
                m3.metric("✅ Jumla Iliyolipwa", f"{total_collected:,.0f}")
                m4.metric("⏳ Jumla ya Baki", f"{total_balance:,.0f}")

                fee_table = []
                for r in fee_records:
                    status = "✅ Amekamilisha (Cleared)" if r[5] <= 0 else "⏳ Ana Baki (Pending)"
                    fee_table.append({
                        "Student Name": r[1],
                        "Class / Course": r[0],
                        "Term / Sem": r[2],
                        "Fee Structure": f"{r[3]:,.0f}",
                        "Amount Paid": f"{r[4]:,.0f}",
                        "Balance": f"{r[5]:,.0f}",
                        "Status": status,
                        "Updated": r[6]
                    })
                df_fees = pd.DataFrame(table_data) if False else pd.DataFrame(fee_table)
                st.dataframe(df_fees, use_container_width=True, hide_index=True)

                st.download_button(
                    "📥 Pakua Taarifa ya Ada Kama Excel (.csv)",
                    data=df_fees.to_csv(index=False),
                    file_name=f"{school_name.replace(' ', '_')}_Fees_Report.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            else:
                st.info("ℹ️ Bado hakuna rekodi za ada zilizohifadhiwa kwa darasa/shule hii.")
    else:
        st.info("ℹ️ Sehemu hii ya alama na ada ni kwa ajili ya Walimu, Wahadhiri, Wakuu wa Shule, Bursar, na Wazazi.")
st.markdown("---")
st.markdown("---")
st.header("🌐 Google AI Study Hub & Neon Cloud Vault (Notes, Mitihani, YouTube Practicals & Inclusive Learning)")

def save_to_neon_hub(country, level, profile, task_type, topic, content):
    try:
        conn = psycopg2.connect(st.secrets["DATABASE_URL"])
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS google_ai_study_vault (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            country TEXT,
            level TEXT,
            student_profile TEXT,
            task_type TEXT,
            topic TEXT,
            content TEXT
        )""")
        c.execute(
            "INSERT INTO google_ai_study_vault (country, level, student_profile, task_type, topic, content) VALUES (%s, %s, %s, %s, %s, %s)",
            (country, level, profile, task_type, topic, content)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"⚠️ Neon Database Error: {e}")
        return False

def load_from_neon_hub():
    try:
        conn = psycopg2.connect(st.secrets["DATABASE_URL"])
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS google_ai_study_vault (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            country TEXT,
            level TEXT,
            student_profile TEXT,
            task_type TEXT,
            topic TEXT,
            content TEXT
        )""")
        conn.commit()
        c.execute("SELECT id, created_at, country, level, student_profile, task_type, topic, content FROM google_ai_study_vault ORDER BY id DESC LIMIT 30")
        rows = c.fetchall()
        conn.close()
        return rows
    except Exception:
        return []

g_col1, g_col2, g_col3 = st.columns(3)
with g_col1:
    g_country = st.selectbox("🌍 Chagua Nchi (Country Curriculum):", [
        "Kenya (CBC / CBE & 8-4-4 KCSE)",
        "Uganda (NCDC & UNEB PLE/UCE/UACE)",
        "Tanzania (TIE & NECTA)",
        "Rwanda (REB & NESA)",
        "Nigeria (NERDC & WAEC/NECO)",
        "South Africa (CAPS & Matric)",
        "United Kingdom (GCSE / A-Level)",
        "United States (Common Core / AP)",
        "Other Country / International"
    ], key="g_cntry")
with g_col2:
    g_level = st.selectbox("🎓 Ngazi ya Masomo:", [
        "Primary School (Grade 1–6 / P1–P7)",
        "Junior & Secondary School (Grade 7–12 / Form 1–4 / S1–S6)",
        "TVET / Technical College",
        "University (Undergraduate / Postgraduate)"
    ], key="g_lvl")
with g_col3:
    g_profile = st.selectbox("🧠 Aina ya Mwanafunzi:", [
        "Standard Learner (Mwanafunzi wa Kawaida)",
        "Deaf / Hard-of-Hearing (Maelezo ya Kuona & Michoro)",
        "Slow Learner (Hatua kwa Hatua & Mifano Rahisi)"
    ], key="g_prof")

g_task = st.radio("📌 Unataka Google AI Ikutengenezee Nini?", [
    "📖 Notes Kamili + Maelezo Rahisi + Video ya Practical (YouTube)",
    "📝 Mtihani Halisi (Exam Paper + Marking Scheme)",
    "📅 Ratiba ya Masomo / Mtihani Kiotomatiki (Auto-Timetable)",
    "🎥 Link ya Mkutano wa Shule (Google Meet)"
], horizontal=True)

g_topic = st.text_input("✍️ Andika Somo na Mada (au Muda wa Mkutano):", key="g_tpc_in")

if st.button("🚀 Tengeneza Kwa Google Gemini & Hifadhi Kwenye Neon", use_container_width=True):
    if not g_topic.strip():
        st.warning("⚠️ Tafadhali andika somo na mada kwanza.")
    else:
        with st.spinner("🧠 Google Gemini inaandaa maudhui na kuhifadhi kwenye Neon PostgreSQL..."):
            if "Google Meet" in g_task:
                cal_q = urllib.parse.quote(g_topic.strip())
                meet_info = f"Mkutano: {g_topic}\nGoogle Meet: https://google.com Calendar: https://google.com{cal_q}"
                save_to_neon_hub(g_country, g_level, g_profile, g_task, g_topic, meet_info)
                st.success(f"✅ Mkutano wa **{g_topic}** umehifadhiwa kwenye Neon!")
                st.markdown("- 🎥 **Anzisha Mkutano Papo Hapo:** [Fungua Google Meet Moja Kwa Moja](https://google.com)")
                st.markdown(f"- 📅 **Weka Kwenye Kalenda ya Walimu/Wazazi:** [Panga Kwenye Google Calendar](https://google.com{cal_q})")
            else:
                prompt_g = f"""You are an expert educator for {g_country} at {g_level} level.
                Student Learning Profile: {g_profile}.
                Task: {g_task}.
                Subject & Topic: {g_topic}.
                Instructions:
                - Follow the official syllabus and exam board standards of {g_country}.
                - If profile is Deaf / Hard-of-Hearing: use clear visual tables, structured bullet points, labeled text diagrams, and visual steps without relying on audio cues.
                - If profile is Slow Learner: break down every concept into small, simple steps with everyday examples and quick check questions.
                - If generating an Exam: provide Section A, Section B, and a full Marking Scheme at the end.
                - If generating Notes: provide clear notes, real-world examples, and a step-by-step AI explanation."""
                ai_out = ask_google_gemini(prompt_g)
                if save_to_neon_hub(g_country, g_level, g_profile, g_task, g_topic, ai_out):
                    st.success("☁️ Imehifadhiwa kwenye Neon PostgreSQL (haitapotea ukifanya Reboot)!")
                st.markdown(ai_out)
                if "Notes" in g_task:
                    try:
                        import re
                        clean_g_topic = re.sub(r'\b(paper\s*\d+|kcse|cbc|notes|exam|past\s*papers?)\b', '', g_topic, flags=re.IGNORECASE).strip()
                        if not clean_g_topic:
                            clean_g_topic = g_topic
                        img_results = list(DDGS().images(
                            f"{clean_g_topic} labeled diagram textbook illustration",
                            region="wt-wt",
                            safesearch="strict",
                            max_results=3
                        ))
                        if img_results:
                            st.markdown(f"#### 🖼️ Michoro & Picha za {g_topic}")
                            img_cols = st.columns(len(img_results))
                            for idx_img, im in enumerate(img_results):
                                with img_cols[idx_img]:
                                    st.image(im["image"], caption=im.get("title", g_topic)[:55], use_container_width=True)
                    except Exception:
                        pass
                yt_q = urllib.parse.quote(f"{g_topic} practical experiment tutorial")
                st.info(f"🎬 **Tazama Video za Vitendo (YouTube Practicals) za {g_topic}:** [Fungua Video za Practical Kwenye YouTube](https://youtube.com{yt_q})")
with st.expander("☁️ Fungua Notes, Mitihani & Ratiba Zilizohifadhiwa Kwenye Neon Database", expanded=False):
    neon_items = load_from_neon_hub()
    if neon_items:
        for item_id, c_at, cntry, lvl, prof, t_type, tpc, cnt in neon_items:
            st.markdown(f"**#{item_id} | {tpc}** — *{cntry}* | `{lvl}` | `{prof}` ({str(c_at)[:16]})")
            with st.container():
                st.markdown(cnt)
            st.markdown("---")
    else:
        st.info("Bado hakuna notes au mitihani iliyohifadhiwa kwenye Neon. Tengeneza ya kwanza hapo juu!")
        

                        
