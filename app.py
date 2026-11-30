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
# =====================================
# 1. PAGE CONFIGURATION & BACKGROUND (MPYA & YA KISASA)
# =====================================
st.set_page_config(page_title="AI Brain School", page_icon="🎓", layout="wide")
page_bg_img = '''
/* WELCOME BANNER CARD */
.welcome-card {
    background: linear-gradient(90deg, rgba(37, 99, 235, 0.35) 0%, rgba(6, 182, 212, 0.25) 100%);
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-radius: 18px;
    padding: 18px 22px;
    margin-bottom: 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
/* CHAT INPUT BOX FIX */
[data-testid="stChatInput"] {
    background-color: rgba(15, 35, 70, 0.95) !important;
    border: 2px solid #38BDF8 !important;
    border-radius: 16px !important;
}
[data-testid="stChatInput"] textarea {
    color: #0F172A !important;
    background-color: #FFFFFF !important;
}
/* AUDIO INPUT BOX FIX */
[data-testid="stAudioInput"] {
    background-color: rgba(30, 58, 138, 0.5) !important;
    border: 1px solid #38BDF8 !important;
    border-radius: 14px !important;
    padding: 8px !important;
}
<style>
/* MAIN BACKGROUND - Rangi ya Bluu ya Kisasa yenye Mng'ao */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #09152B 0%, #122B54 50%, #1B4985 100%);
    font-family: 'Segoe UI', sans-serif;
}
/* HEADER */
[data-testid="stHeader"] {
    background: rgba(9, 21, 43, 0.85);
    backdrop-filter: blur(10px);
}
/* MAIN CONTENT CARD - Kioo cha Kisasa (Glassmorphism) */
[data-testid="stMainBlockContainer"] {
    background: rgba(15, 35, 70, 0.85);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(96, 165, 250, 0.35);
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.45);
    border-radius: 22px;
    padding: 2rem;
    margin-top: 1rem;
    color: #F8FAFC;
}
/* SIDEBAR */
[data-testid="stSidebar"] {
    background: #081224;
    border-right: 1px solid rgba(96, 165, 250, 0.2);
}
/* HEADINGS */
h1 {
    background: linear-gradient(90deg, #60A5FA, #34D399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 900 !important;
}
h2, h3 {
    color: #93C5FD !important;
    font-weight: 700 !important;
}
/* NORMAL TEXT */
p, label, .stMarkdown {
    color: #F1F5F9 !important;
}
/* INPUT BOXES & SELECT BOXES */
input, textarea, div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    color: #0F172A !important;
    border-radius: 12px !important;
    border: 2px solid #38BDF8 !important;
    font-weight: 500 !important;
}
/* FILE UPLOADER FIX (Ili maandishi yasipotee) */
[data-testid="stFileUploader"] section {
    background-color: rgba(255, 255, 255, 0.95) !important;
    border-radius: 12px !important;
    border: 2px dashed #38BDF8 !important;
}
[data-testid="stFileUploader"] section span, 
[data-testid="stFileUploader"] section small,
[data-testid="stFileUploader"] section button {
    color: #0F172A !important;
}
/* ALL BUTTONS (Pamoja na Form Submit Button!) */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(90deg, #2563EB 0%, #06B6D4 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 14px !important;
    font-weight: 800 !important;
    font-size: 1.05rem !important;
    padding: 0.75rem 1.5rem !important;
    box-shadow: 0 4px 15px rgba(6, 182, 212, 0.4) !important;
    transition: all 0.3s ease !important;
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
    background: linear-gradient(90deg, #1D4ED8 0%, #0891B2 100%) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(6, 182, 212, 0.6) !important;
}
/* ALERTS / INFO BOXES (Ili ujumbe wa "Karibu tena" usomeke vizuri) */
[data-testid="stAlert"] {
    background-color: rgba(14, 165, 233, 0.22) !important;
    border: 1px solid #38BDF8 !important;
    border-radius: 14px !important;
}
[data-testid="stAlert"] p {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}
/* CHAT MESSAGES */
[data-testid="stChatMessage"] {
    background: rgba(30, 58, 138, 0.45) !important;
    border: 1px solid rgba(147, 197, 253, 0.25) !important;
    border-radius: 16px !important;
    padding: 12px !important;
    margin-bottom: 10px !important;
}
/* TABS */
button[data-baseweb="tab"] {
    color: #CBD5E1 !important;
    font-weight: 700 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #38BDF8 !important;
    border-bottom-color: #38BDF8 !important;
}
/* HERO IMAGE STYLING */
.hero-banner {
    width: 100%;
    height: 180px;
    object-fit: cover;
    border-radius: 16px;
    margin-bottom: 15px;
    border: 2px solid rgba(56, 189, 248, 0.5);
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4);
}
/* MOBILE FRIENDLY */
@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"] {
        padding: 1rem;
        border-radius: 14px;
    }
    h1 {
        font-size: 1.75rem !important;
    }
    .hero-banner {
        height: 140px;
    }
}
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
    st.subheader("The Ultimate School Operating System")    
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
    if st.session_state.user_pic and os.path.exists(st.session_state.user_pic):
        st.image(st.session_state.user_pic, width=120, caption="Profile Yako")
    else:
        st.info("👤 Hakuna picha ya profile.")
    st.write(f"👤 **{st.session_state.user_name}**")
    st.write(f"🏷️ *{st.session_state.user_role}*")
    groq_api_key = st.text_input("Groq API Key:", type="password", value="" + st.secrets.get("GROQ_API_KEY","") + "")
    if st.button("🚪 Toka (Logout)", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.messages = [] 
        st.rerun()
    st.divider()
    level = st.selectbox("Ngazi ya Elimu / Level:", [
        "Pre-Primary (PP1 - PP2)", "Lower Primary (Grade 1 - 3)", "Upper Primary (Grade 4 - 6)", 
        "Junior Secondary (Grade 7 - 9)", "Senior Secondary (Grade 10 - 12)", 
        "TVET / Vocational", "College / University"
    ])
    language = st.selectbox("Lugha / Language:", [
        "English", "Kiswahili", "French (Français)", "Chinese (中文)", 
        "Spanish (Español)", "Arabic (العربية)", "German (Deutsch)", 
        "Japanese (日本語)", "Portuguese (Português)", "Hindi (हिन्दी)"
    ])
    teaching_style = st.selectbox("Mtindo wa Kufundisha / Teaching Style:", [
        "Kawaida (Normal Chat)",
        "Mwalimu wa Hatua kwa Hatua (Step-by-Step Tutor)",
        "Kirafiki (Friend Mode)"
    ])
    st.divider()
    if st.button("🗑️ Clear Chat Screen", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
# KADI 3 ZA TAKWIMU ZA HARAKA (QUICK STATUS BAR)
col_a, col_b, col_c = st.columns(3)
col_a.metric("📚 Ngazi (Level)", level.split("("))
col_b.metric("🌍 Lugha", language.split("("))
col_c.metric("🧠 Mtindo", teaching_style.split("("))
# =====================================
# 6. GROQ AI CONFIGURATION & SCHOOL-WIDE INTELLIGENCE
# =====================================
MODEL_NAME = "openai/gpt-oss-120b"
if not groq_api_key:
    st.warning("⚠️ Tafadhali weka Groq API Key yako kwenye Sidebar.")
    st.stop()
groq_client = Groq(api_key=groq_api_key)
def get_tts_lang(lang_name):
    mapping = {"English": "en", "Kiswahili": "sw", "French (Français)": "fr", "Chinese (中文)": "zh-CN", "Spanish (Español)": "es", "Arabic (العربية)": "ar", "German (Deutsch)": "de", "Japanese (日本語)": "ja", "Portuguese (Português)": "pt", "Hindi (हिन्दी)": "hi"}
    return mapping.get(lang_name, "en")
def get_sr_lang(lang_name):
    mapping = {"English": "en-US", "Kiswahili": "sw-KE", "French (Français)": "fr-FR", "Chinese (中文)": "zh-CN", "Spanish (Español)": "es-ES", "Arabic (العربية)": "ar-SA", "German (Deutsch)": "de-DE", "Japanese (日本語)": "ja-JP", "Portuguese (Português)": "pt-PT", "Hindi (हिन्दी)": "hi-IN"}
    return mapping.get(lang_name, "en-US")
def pata_system_prompt(role, level, language, style):
    level_instructions = {
        "Pre-Primary (PP1 - PP2)": "Mtumiaji ni mtoto mdogo sana. Tumia maneno rahisi sana, mifano ya vitu vya kuchezea. Jibu kwa sentensi moja au mbili fupi. Tumia emojis nyingi.",
        "Lower Primary (Grade 1 - 3)": "Mtumiaji ni mwanafunzi mdogo. Tumia lugha rahisi sana, mifano ya nyumbani. Weka majibu mafupi.",
        "Upper Primary (Grade 4 - 6)": "Mtumiaji ni mwanafunzi wa darasa la juu la msingi. Tumia lugha nzuri lakini rahisi, na mifano halisi.",
        "Junior Secondary (Grade 7 - 9)": "Mtumiaji ni mwanafunzi wa JSS. Mpe maelezo ya kina kiasi, na changamoto kidogo za kufikiri.",
        "Senior Secondary (Grade 10 - 12)": "Mtumiaji ni mwanafunzi wa sekondari. Mpe majibu ya kina, yenye mifano ya kitaalamu.",
        "TVET / Vocational": "Mtumiaji ni mwanafunzi wa TVET. Fokus kwenye ujuzi wa vitendo (practical skills).",
        "College / University": "Mtumiaji ni mwanafunzi wa chuo. Mpe majibu ya kitaaluma, yenye kina, na uchambuzi wa hali ya juu."
    }
    base = f"Wewe ni 'AI Brain School', mfumo mahiri wa AI unaoendesha shule nzima. Jibu kwa lugha ya {language} PEKEE. Ngazi ni {level}. {level_instructions.get(level, '')} Toa majibu ya vitendo, yenye kueleweka, na yenye huruma."
    if style == "Mwalimu wa Hatua kwa Hatua (Step-by-Step Tutor)":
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
# -------------------------------------
# TAB 1: CHAT & LEARN
# -------------------------------------
with tab1:
    if len(st.session_state.messages) > 0:
        st.info("👋 Karibu tena! Nimekumbuka mazungumzo yetu ya nyuma.")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("image_url"):
                st.image(message["image_url"], width=350)
    audio_value = st.audio_input("Bonyeza maikrofoni kuzungumza nami...")
    prompt = None
    if audio_value:
        audio_bytes = audio_value.getvalue()
        audio_hash = hashlib.sha256(audio_bytes).hexdigest()
        if audio_hash != st.session_state.last_audio_hash:
            st.session_state.last_audio_hash = audio_hash
            st.info(f"Inasikiliza kwa lugha ya {language}...")
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp_file:
                    tmp_file.write(audio_bytes)
                    tmp_file_path = tmp_file.name
                audio = AudioSegment.from_file(tmp_file_path)
                wav_path = tmp_file_path + ".wav"
                audio.export(wav_path, format="wav", parameters=["-acodec", "pcm_s16le"])
                r = sr.Recognizer()
                with sr.AudioFile(wav_path) as source:
                    r.adjust_for_ambient_noise(source, duration=0.5)
                    audio_data = r.record(source)
                    sr_lang_code = get_sr_lang(language)
                    prompt = r.recognize_google(audio_data, language=sr_lang_code)
                st.success(f"Umesema: {prompt}")
                os.remove(tmp_file_path)
                os.remove(wav_path)
            except Exception as e:
                st.error(f"Sauti haijaeleweka: {e}")
    text_input = st.chat_input("Andika swali lako au changamoto yako hapa...")
    if text_input: prompt = text_input
    if prompt:
        save_message(st.session_state.user_name, "user", prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            system_prompt = pata_system_prompt(st.session_state.user_role, level, language, teaching_style)
            try:
                context_messages = [{"role": "system", "content": system_prompt}] + st.session_state.messages[-6:]
                stream = groq_client.chat.completions.create(model=MODEL_NAME, messages=context_messages, stream=True)
                full_response = st.write_stream(chunk.choices[0].delta.content or "" for chunk in stream)
                image_words = ["picture", "image", "diagram", "picha", "mchoro"]
                if any(word in prompt.lower() for word in image_words):
                    with st.spinner("Inatafuta picha..."):
                        image_url = tafuta_picha(prompt)
                        if image_url: st.image(image_url, caption=prompt, width=350)
                tts_lang_code = get_tts_lang(language)
                tts = gTTS(text=full_response, lang=tts_lang_code)
                audio_output = io.BytesIO()
                tts.write_to_fp(audio_output)
                audio_output.seek(0)
                st.audio(audio_output, format="audio/mp3")
                save_message(st.session_state.user_name, "assistant", full_response, None)
                st.session_state.messages.append({"role": "assistant", "content": full_response, "image_url": None})
            except Exception as e:
                st.error(f"Groq API Error: {e}")
# -------------------------------------
# TAB 2: AI AUTOMATION
# -------------------------------------
with tab2:
    st.header("⚡ AI Automation Center")
    st.write(f"Zana hizi zimeandaliwa kwa ajili ya: **{st.session_state.user_role}**")
    task = st.selectbox("Chagua Zana / Select Tool:", 
        ["Tengeneza Notes / Lesson Notes", "Tengeneza Mtihani / Quiz", "Andaa Barua / Draft Letter", "Tengeneza Ratiba / Timetable", "Andaa Hotuba / Speech Writing"])
    topic = st.text_input("Weka Mada au Maelezo / Enter Topic or Details:")
    if st.button("🚀 Tengeneza Sasa / Generate Now", use_container_width=True):
        if topic:
            with st.spinner("Inatengeneza..."):
                auto_prompt = f"Act as a professional school assistant. Generate {task} for '{topic}' for the {level} level. Reply strictly in {language}."
                response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": auto_prompt}])
                st.success("Kazi Imekamilika!")
                st.markdown(response.choices[0].message.content)
                st.download_button("📥 Pakua Faili", data=response.choices[0].message.content, file_name=f"AI_Brain_{task}.txt", mime="text/plain")
        else:
            st.warning("Tafadhali weka maelezo au mada kwanza.")
# -------------------------------------
# TAB 3: SHULE SOLUTION HUB
# -------------------------------------
with tab3:
    st.header("🧠 Shule Solution Hub (Mshauri wa AI)")
    st.write(f"Unazungumza kama: **{st.session_state.user_role}**")
    challenge = st.text_area("Eleza Changamoto Yako Hapa:")
    if st.button("🔍 Chambua na Nipe Suluhisho", use_container_width=True):
        if challenge.strip() == "":
            st.warning("Tafadhali andika changamoto yako kwanza.")
        else:
            with st.spinner("AI inachambua changamoto yako..."):
                solution_prompt = f"Wewe ni mshauri mkuu wa elimu. Mtumiaji ni {st.session_state.user_role}. Changamoto: '{challenge}'. Ngazi: {level}. Toa uchambuzi wa chanzo, hatua 3-5 za vitendo, na ushauri. Jibu kwa {language}."
                try:
                    response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": solution_prompt}])
                    result = response.choices[0].message.content
                    st.success("Suluhisho Limeandaliwa!")
                    st.markdown(result)
                    st.download_button("📥 Pakua Mpango", data=result, file_name="Suluhisho_la_Changamoto.txt", mime="text/plain")
                except Exception as e:
                    st.error(f"Hitilafu: {e}")
# -------------------------------------
# TAB 4: PARENT & CAREER HUB
# -------------------------------------
with tab4:
    st.header("👨‍👩‍👧 Parent & Career Hub")
    col_pc1, col_pc2 = st.columns(2)
    with col_pc1:
        st.subheader("📝 Andaa Ripoti ya Mzazi")
        student_name_input = st.text_input("Jina la Mwanafunzi:", key="parent_student_input")
        teacher_notes = st.text_area("Maelezo mafupi ya mwanafunzi:")
        if st.button("Andaa Ripoti", use_container_width=True):
            if student_name and teacher_notes:
                with st.spinner("Inaandaa ripoti..."):
                    report_prompt = f"Andika ripoti nzuri ya maendeleo kwa mzazi wa {student_name}. Maelezo: '{teacher_notes}'. Jibu kwa {language}."
                    response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": report_prompt}])
                    st.success("Ripoti Imekamilika!")
                    st.markdown(response.choices[0].message.content)
                    st.download_button("📥 Pakua Ripoti", data=response.choices[0].message.content, file_name=f"Ripoti_{student_name}.txt", mime="text/plain")
            else:
                st.warning("Tafadhali jaza jina la mwanafunzi na maelezo.")
    with col_pc2:
        st.subheader("🎓 Ushauri wa Kazi (Career)")
        interests = st.text_area("Unapenda nini?")
        if st.button("Nipe Ushauri", use_container_width=True):
            if interests:
                with st.spinner("Inatafuta ushauri..."):
                    career_prompt = f"Mshauri wa kazi kwa mwanafunzi wa {level}. Anapenda: '{interests}'. Pendekeza kazi 3, masomo ya kuzingatia, na kwa nini. Jibu kwa {language}."
                    response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": career_prompt}])
                    st.success("Ushauri Umekamilika!")
                    st.markdown(response.choices[0].message.content)
            else:
                st.warning("Tafadhali andika unachopenda.")
# -------------------------------------
# TAB 5: GRADING & ANALYSIS
# -------------------------------------
with tab5:
    st.header("📊 Mfumo wa Alama na Uchambuzi")
    if st.session_state.user_role not in ["Mwalimu (Teacher)", "Mkuu wa Shule (Principal)"]:
        st.warning("⚠️ Sehemu hii imetengenezwa kwa ajili ya Walimu na Wakuu pekee.")
    else:
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            student_name_input = st.text_input("Jina la Mwanafunzi:", key="parent_grading_student_input")
            subject_input = st.text_input("Somo:")
        with col_g2:
            score_input = st.number_input("Alama Alizopata:", min_value=0.0, max_value=100.0, step=1.0)
            total_input = st.number_input("Jumla ya Alama:", min_value=1.0, max_value=100.0, value=20.0, step=1.0)
        if st.button("💾 Hifadhi Alama"):
            if student_name_input and subject_input:
                save_grade(student_name_input, subject_input, score_input, total_input, st.session_state.user_name)
                st.success(f"Alama za {student_name_input} zimehifadhiwa!")
            else:
                st.error("Tafadhali jaza jina la mwanafunzi na somo.")
        st.divider()
        st.subheader("Historia ya Alama")
        past_grades = get_grades(st.session_state.user_name)
        if past_grades:
            for grade in past_grades:
                st.write(f"- **{grade[0]}** | {grade[1]} | Alama: **{grade[2]}/{grade[3]}** | Tarehe: {grade[4]}")
        else:
            st.info("Bado hujaweka alama yoyote.")
        st.divider()
        st.subheader("🧠 AI Remedial Analysis")
        if past_grades:
            unique_students = list(set([g[0] for g in past_grades]))
            selected_student = st.selectbox("Chagua Mwanafunzi:", unique_students)
            if st.button("🚀 Chambua na Nipe Ushauri"):
                student_data = [g for g in past_grades if g[0] == selected_student]
                grades_summary = "".join([f"- {g[1]}: {g[2]}/{g[3]}\n" for g in student_data])
                with st.spinner("AI inachambua alama..."):
                    analysis_prompt = f"Mwalimu mtaalamu. Mwanafunzi: {selected_student}. Alama: {grades_summary}. Toa mpango wa kumsaidia. Jibu kwa {language}."
                    try:
                        response = groq_client.chat.completions.create(model=MODEL_NAME, messages=[{"role": "user", "content": analysis_prompt}])
                        result_text = response.choices[0].message.content
                        st.success("Uchambuzi Umekamilika!")
                        st.markdown(result_text)
                        st.download_button("📥 Pakua Mpango", data=result_text, file_name=f"Plan_{selected_student}.txt", mime="text/plain")
                    except Exception as e:
                        st.error(f"Hitilafu: {e}")
