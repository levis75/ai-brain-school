import streamlit as st
from google import genai
from groq import Groq
from ddgs import DDGS
import urllib.parse
import hashlib
import base64
import re
from io import BytesIO
from docx import Document
def make_docx_bytes(title_text, body_text):
    doc = Document()
    doc.add_heading("AI Brain School Global", level=0)
    doc.add_heading(title_text, level=1)
    for line in body_text.split("\n"):
        clean_line = line.replace("**", "").replace("###", "").replace("##", "").strip()
        if clean_line:
            doc.add_paragraph(clean_line)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
try:
    import psycopg2
    HAS_PG = True
except ImportError:
    HAS_PG = False

st.set_page_config(page_title="AI Brain School Global", page_icon="🎓", layout="wide")

st.markdown("""
<style>
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #09152B 0%, #0F2346 100%);
    color: #F8FAFC;
    font-family: 'Segoe UI', sans-serif;
}
[data-testid="stSidebar"] {
    background: #081224;
    border-right: 1px solid rgba(96, 165, 250, 0.25);
}
h1, h2, h3 { color: #60A5FA !important; font-weight: 800 !important; }
p, label, .stMarkdown { color: #F8FAFC !important; }
input, textarea, div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    color: #0F172A !important;
    border-radius: 10px !important;
}
.stButton button, [data-testid="stDownloadButton"] button, [data-testid="stFormSubmitButton"] button {
    background: linear-gradient(90deg, #2563EB 0%, #06B6D4 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
}
.stButton button p, [data-testid="stDownloadButton"] button p, [data-testid="stFormSubmitButton"] button p {
    color: #FFFFFF !important;
}
</style>
""", unsafe_allow_html=True)

def get_db():
    if not HAS_PG:
        return None
    db_url = st.secrets.get("DATABASE_URL") or st.secrets.get("DATABASE_URL_POOLED")
    if not db_url:
        return None
    try:
        return psycopg2.connect(db_url)
    except Exception:
        return None

def init_db():
    conn = get_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS school_users (
                        id SERIAL PRIMARY KEY,
                        full_name TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        role TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS school_vault (
                        id SERIAL PRIMARY KEY,
                        user_email TEXT NOT NULL,
                        pillar TEXT NOT NULL,
                        topic TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

init_db()

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def save_to_vault(email, pillar, topic, content):
    conn = get_db()
    if conn and email:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO school_vault (user_email, pillar, topic, content) VALUES (%s, %s, %s, %s)",
                    (email, pillar, topic, content)
                )
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

def fetch_vault(email):
    conn = get_db()
    if conn and email:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, pillar, topic, content, created_at FROM school_vault WHERE user_email = %s ORDER BY id DESC LIMIT 20",
                    (email,)
                )
                rows = cur.fetchall()
            conn.close()
            return rows
        except Exception:
            conn.close()
    return []

COUNTRY_CURRICULA = {
    "🇰🇪 Kenya": ["Kenya CBC / CBE (KICD)", "Kenya 8-4-4 (KNEC / KCSE)", "Kenya TVET / University (KUCCPS)"],
    "🇹🇿 Tanzania": ["Tanzania TIE Curriculum (NECTA)", "Tanzania NACTE / University"],
    "🇺🇬 Uganda": ["Uganda NCDC Curriculum (UNEB)", "Uganda BTVET / University"],
    "🇷🇼 Rwanda": ["Rwanda REB Competence-Based (NESA)", "Rwanda TVET / University"],
    "🇳🇬 Nigeria": ["Nigeria NERDC (WAEC / NECO / JAMB)", "Nigeria NUC University"],
    "🇿🇦 South Africa": ["South Africa CAPS (DBE / IEB)", "South Africa Higher Education"],
    "🇬🇧 United Kingdom": ["UK National Curriculum (KS1-KS4 / GCSE)", "UK A-Levels", "UK Higher Education (BSc/MSc)"],
    "🇺🇸 United States": ["US Common Core / K-12", "US Advanced Placement (AP)", "US College / University"],
    "🇨🇳 China": ["China National Curriculum (Primary / Zhongkao)", "China Gaokao Senior Secondary", "China Higher Education"],
    "🌍 International": ["Cambridge International (Primary / IGCSE / A-Level)", "International Baccalaureate (PYP / MYP / DP)"],
    "🌐 Other Country (Custom)": ["National Curriculum of Selected Country"]
}

ACADEMIC_LEVELS = [
    "Primary School (Grade 1–6 / Standard 1–7 / P1–P7)",
    "Junior Secondary / Middle School (Grade 7–9 / Form 1–2 / JSS)",
    "Senior Secondary / High School (Grade 10–12 / Form 3–4 / O-Level)",
    "Pre-University / A-Level (Form 5–6 / Grade 12–13)",
    "TVET / Technical College / Diploma",
    "University Undergraduate (Bachelor's Degree)",
    "University Postgraduate (Master's / PhD)"
]

GEMINI_KEY = st.secrets.get("GEMINI_API_KEY", "")
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

def live_web_search(query, country_name=""):
    try:
        with DDGS() as ddgs:
            res = list(ddgs.text(f"{query} {country_name} syllabus curriculum", max_results=4))
        return "\n".join([f"- {r.get('title', '')}: {r.get('body', '')}" for r in res]) if res else ""
    except Exception:
        return ""

def generate_ai_content(user_prompt, system_role="Expert Educator", country_ctx="", curr_ctx="", level_ctx="", lang_pref="Auto-Detect (Match User Input)"):
    sources = live_web_search(user_prompt[:100], country_ctx)
    lang_rule = (
        "Detect the exact language used in 'User Request' (English, Kiswahili, French, Arabic, Chinese, Spanish, German, etc.) and write 100% of your response in that exact language."
        if lang_pref == "Auto-Detect (Match User Input)"
        else f"Write 100% of your response in {lang_pref}, unless the user explicitly asks for another language inside their request."
    )

    full_prompt = f"""Role: {system_role} at AI Brain School Global.
Target Country: {country_ctx}
Official Curriculum / Exam Board: {curr_ctx}
Academic Level: {level_ctx}

Live Web References:
{sources}

User Request:
{user_prompt}

CRITICAL INSTRUCTIONS:
1. STRICT COUNTRY & LEVEL ALIGNMENT: Tailor all terminology, grading systems, examples, standards, and syllabus structure strictly to {country_ctx} ({curr_ctx}) at the {level_ctx} level.
2. STRICT LANGUAGE RULE: {lang_rule} (If responding in Kiswahili, use standard academic Kiswahili).
3. NO PLACEHOLDERS OR MOCKS: Generate complete, real, ready-to-use academic work (full notes, full tables for Schemes of Work/Lesson Plans, complete exam papers with marking schemes, or full university/secondary project documentation and code).
4. Format clearly with markdown headings, bullet points, and structured tables."""

    if gemini_client:
        for model_id in ["gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash"]:
            try:
                resp = gemini_client.models.generate_content(model=model_id, contents=full_prompt)
                if resp and resp.text:
                    return resp.text
            except Exception:
                continue

    try:
        groq_c = Groq(api_key=st.secrets["GROQ_API_KEY"])
        bad_words = ("whisper", "guard", "orpheus", "tts", "audio", "vision", "playai")
        avail = [m.id for m in groq_c.models.list().data if not any(w in m.id.lower() for w in bad_words)]
        # Chagua Llama kwanza kwa kuwa ina kikomo kikubwa zaidi kuliko Qwen
        m_id = next((m for m in avail if "llama" in m.lower()), avail[0])
        r = groq_c.chat.completions.create(
            model=m_id,
            messages=[{"role": "user", "content": full_prompt}],
            temperature=0.3,
            max_tokens=950
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"⚠️ Hitilafu ya AI / AI Error: {e}"
def fetch_youtube_videos(topic, max_vids=2):
    videos = []
    try:
        with DDGS() as ddgs:
            res = list(ddgs.videos(f"{topic} practical experiment tutorial lecture", max_results=max_vids))
        for v in res:
            url = v.get("content") or v.get("embed_url") or ""
            if "youtube.com" in url or "youtu.be" in url:
                videos.append((v.get("title", topic), url))
    except Exception:
        pass
    return videos

def fetch_topic_diagrams(topic, max_imgs=3):
    clean_t = re.sub(r'\b(make\s*a|write\s*a|create\s*a|project|practical|paper\s*\d+|kcse|cbc|notes|exam|past\s*papers?|form\s*\d+|grade\s*\d+)\b', '', topic, flags=re.IGNORECASE).strip()
    if not clean_t:
        clean_t = topic
    try:
        with DDGS() as ddgs:
            return list(ddgs.images(f"{clean_t} diagram apparatus anatomy structure wikimedia", region="wt-wt", safesearch="strict", max_results=max_imgs))
    except Exception:
        return []
def fetch_topic_diagrams(topic, max_imgs=3):
    clean_t = re.sub(r'\b(make\s*a|write\s*a|create\s*a|project|practical|paper\s*\d+|kcse|cbc|notes|exam|past\s*papers?|form\s*\d+|grade\s*\d+)\b', '', topic, flags=re.IGNORECASE).strip()
    if not clean_t:
        clean_t = topic
    try:
        with DDGS() as ddgs:
            return list(ddgs.images(f"{clean_t} diagram apparatus anatomy structure wikimedia", region="wt-wt", safesearch="strict", max_results=max_imgs))
    except Exception:
        return []

def fetch_web_resources(query, country_name=""):
    """Inatafuta PDF, vitabu, notes, schemes, projects, na past papers halisi mtandaoni."""
    links = []
    try:
        with DDGS() as ddgs:
            res = list(ddgs.text(f"{query} {country_name} pdf OR teacher.co.ke OR knec OR kicd", max_results=4))
        for r in res:
            title = r.get("title", "")
            href = r.get("href", "")
            if href:
                links.append((title, href))
    except Exception:
        pass
    return links

if "user" not in st.session_state:
    st.session_state.user = None
if st.session_state.user is None:
    st.title("🎓 AI Brain School Global")
    st.subheader("Global Digital Education Platform (Primary to University) — Login or Register")

    tab_login, tab_reg = st.tabs(["🔐 Ingia (Login)", "📝 Jisajili (Create Account)"])

    with tab_login:
        with st.form("login_form"):
            l_email = st.text_input("Barua Pepe (Email):")
            l_pw = st.text_input("Nenosiri (Password):", type="password")
            submit_login = st.form_submit_button("Ingia Kwenye Mfumo / Login", use_container_width=True)
            if submit_login:
                conn = get_db()
                if conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT full_name, email, role FROM school_users WHERE email = %s AND password_hash = %s",
                            (l_email.strip().lower(), hash_pw(l_pw))
                        )
                        row = cur.fetchone()
                    conn.close()
                    if row:
                        st.session_state.user = {"name": row[0], "email": row[1], "role": row[2]}
                        st.rerun()
                    else:
                        st.error("Barua pepe au nenosiri si sahihi / Invalid email or password.")
                else:
                    st.error("Database haijaunganishwa. Hakikisha DATABASE_URL ipo kwenye Secrets.")

    with tab_reg:
        with st.form("reg_form"):
            r_name = st.text_input("Jina Kamili / Full Name:")
            r_email = st.text_input("Barua Pepe / Email:")
            r_role = st.selectbox("Cheo / Role:", ["Student / Mwanafunzi", "Teacher / Lecturer (Mwalimu)", "Parent / School Admin"])
            r_pw = st.text_input("Tengeneza Nenosiri / Create Password:", type="password")
            submit_reg = st.form_submit_button("Jisajili Sasa / Register", use_container_width=True)
            if submit_reg:
                if not r_name or not r_email or not r_pw:
                    st.warning("Tafadhali jaza sehemu zote / Please fill all fields.")
                else:
                    conn = get_db()
                    if conn:
                        try:
                            with conn.cursor() as cur:
                                cur.execute(
                                    "INSERT INTO school_users (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                                    (r_name.strip(), r_email.strip().lower(), hash_pw(r_pw), r_role)
                                )
                            conn.commit()
                            conn.close()
                            st.success("Akaunti imeundwa! Ingia sasa kupitia tab ya 'Ingia (Login)'.")
                        except Exception:
                            conn.close()
                            st.error("Barua pepe hii tayari imesajiliwa / Email already registered.")
                    else:
                        st.error("Database haijaunganishwa. Hakikisha DATABASE_URL ipo kwenye Secrets.")
    st.stop()

user = st.session_state.user
with st.sidebar:
    st.title("🎓 AI Brain School")
    st.write(f"👤 **{user['name']}**")
    st.caption(f"Role: {user['role']}")
    st.divider()

    sel_country = st.selectbox("🌍 Country / Nchi:", list(COUNTRY_CURRICULA.keys()))
    if sel_country == "🌐 Other Country (Custom)":
        custom_c = st.text_input("Type Country Name (e.g., India, Germany, Brazil):", value="India")
        active_country = custom_c.strip() or "Global"
        curriculum = st.text_input("Curriculum / Exam Board:", value=f"{active_country} National Curriculum")
    else:
        active_country = sel_country
        curriculum = st.selectbox("📘 Curriculum / Mtaala:", COUNTRY_CURRICULA[sel_country])

    level = st.selectbox("📚 Academic Level (Primary -> University):", ACADEMIC_LEVELS)
    language_pref = st.selectbox("🗣️ Language / Lugha:", [
        "Auto-Detect (Match User Input)",
        "English",
        "Kiswahili",
        "French (Français)",
        "Arabic (العربية)",
        "Chinese (中文)",
        "Spanish (Español)",
        "German (Deutsch)"
    ])
    st.divider()
    if st.button("🚪 Toka / Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()

st.title("🎓 AI Brain School Global")
st.caption(f"**{active_country}** | **{curriculum}** | **{level}** | Language: **{language_pref}**")
t1, t2, t3, t4, t5, t6 = st.tabs([
    "👨‍🏫 1. Teacher Assistant",
    "🎓 2. Personal Tutor",
    "📊 3. Exam & Grading",
    "📚 4. Digital Library & Practicals",
    "🧭 5. Career Guidance",
    "🛡️ 6. Admin Dashboard"
])
with t1:
    st.subheader("👨‍🏫 AI Teacher & Lecturer Assistant")
    doc_type = st.selectbox("Select Resource to Generate:", [
        "Scheme of Work / Course Outline",
        "Lesson Plan / Lecture Plan",
        "Comprehensive Lesson / Lecture Notes",
        "Exam Paper + Marking Scheme / Rubric",
        "Capstone / School Project Guide (e.g., KCSE Computer Paper 3, Science Fair, University Project)"
    ])
    t_topic = st.text_input("Enter Subject/Course, Topic, and Duration (in any language):", key="t1_input")
    if st.button("🚀 Generate Teaching Resource", key="t1_btn", use_container_width=True):
        if t_topic.strip():
            with st.spinner("Google AI inatafuta nyenzo halisi mtandaoni & kuandaa kazi yako..."):
                web_links = fetch_web_resources(f"{doc_type} {t_topic}", active_country)
                if web_links:
                    st.info("🌐 **Nyenzo & PDF Halisi Kutoka Mtandaoni (Vyanzo vya Ziada):**")
                    for w_title, w_url in web_links:
                        st.markdown(f"- 🔗 [{w_title}]({w_url})")

                extra_format = (
                    "Format strictly like an official National Exam Paper with Exam Header, numbered questions, exact mark allocations like (1 mark), (2 marks), dotted answer lines (..........), and a Marking Scheme at the end."
                    if "Exam Paper" in doc_type else
                    "Format with complete structured tables, clear headings, local examples, and ready-to-use classroom/academic details."
                )
                prompt = f"Create a complete, ready-to-use {doc_type}. Topic & Details: {t_topic}. {extra_format}"
                out = generate_ai_content(prompt, "Senior National Exam Setter & Curriculum Developer", active_country, curriculum, level, language_pref)
                save_to_vault(user["email"], f"Teacher Assistant ({active_country})", t_topic, out)
                st.markdown(out)

                q_imgs = fetch_topic_diagrams(t_topic, max_imgs=3)
                if q_imgs:
                    st.markdown(f"#### 🖼️ Michoro & Vielelezo ({t_topic})")
                    d_cols = st.columns(len(q_imgs))
                    for idx_d, im_d in enumerate(q_imgs):
                        with d_cols[idx_d]:
                            st.image(im_d["image"], caption=im_d.get("title", t_topic)[:45], use_container_width=True)

                st.download_button("📥 Download Document (.txt)", data=out, file_name="AI_Brain_School_Work.txt")
                st.download_button(
                    "📄 Pakua Kama Word (.docx) Tayari Ku-Print",
                    data=make_docx_bytes(f"{doc_type}: {t_topic}", out),
                    file_name="AI_Brain_School_Work.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )
        else:
            st.warning("Please enter a subject and topic first.")
with t2:
    st.subheader("🎓 AI Personal Tutor (Step-by-Step Learning: Primary to University)")
    if "tutor_chat" not in st.session_state:
        st.session_state.tutor_chat = []

    with st.expander("📸 Upload Homework / Assignment Photo for Step-by-Step Correction", expanded=False):
        hw_file = st.file_uploader("Upload image of notebook, textbook, or assignment:", type=["jpg", "jpeg", "png"], key="tutor_img")
        hw_q = st.text_input("What do you need help with in this image?", key="tutor_img_q")
        if hw_file and st.button("🔍 Grade & Teach Step-by-Step", key="btn_hw_img"):
            with st.spinner("AI Tutor is reviewing your work..."):
                try:
                    img_b64 = base64.b64encode(hw_file.getvalue()).decode("utf-8")
                    mime = hw_file.type or "image/jpeg"
                    groq_c = Groq(api_key=st.secrets["GROQ_API_KEY"])
                    v_prompt = f"You are a patient personal tutor for {active_country} ({curriculum}, {level}). Language preference: {language_pref} (if Auto-Detect, match '{hw_q}'). Examine the uploaded homework image, identify any errors gently, and teach step-by-step until the student masters the concept."
                    v_res = groq_c.chat.completions.create(
                        model="llama-3.2-90b-vision-preview",
                        messages=[{"role": "user", "content": [{"type": "text", "text": v_prompt}, {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}}]}],
                        max_tokens=1500
                    )
                    ans = v_res.choices[0].message.content
                    st.session_state.tutor_chat.append({"role": "user", "content": f"📸 [Homework Image] {hw_q}"})
                    st.session_state.tutor_chat.append({"role": "assistant", "content": ans})
                    st.rerun()
                except Exception as e:
                    st.error(f"Error reading image: {e}")

    for msg in st.session_state.tutor_chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_q = st.chat_input("Ask any question or type a topic you don't understand (in any language)...")
    if user_q:
        st.session_state.tutor_chat.append({"role": "user", "content": user_q})
        with st.chat_message("user"):
            st.markdown(user_q)
        with st.chat_message("assistant"):
            with st.spinner("Tutor is explaining step-by-step..."):
                ans = generate_ai_content(
                    f"Teach this student step-by-step in clear, level-appropriate terms until they understand. Include a quick check-up question at the end. Student query: {user_q}",
                    "Patient One-on-One Personal Tutor",
                    active_country, curriculum, level, language_pref
                )
                st.markdown(ans)
                st.session_state.tutor_chat.append({"role": "assistant", "content": ans})
with t3:
    st.subheader("📊 AI Exam & Grading System (Automated Marking & Weakness Analysis)")
    g_mode = st.radio("Select Mode:", ["📝 Grade Student Answers & Identify Weak Areas", "🧪 Generate Official Practice Exam + Marking Scheme"])
    if g_mode == "📝 Grade Student Answers & Identify Weak Areas":
        exam_qs = st.text_area("1. Paste Exam Questions (or Exam Topic):", height=120)
        student_ans = st.text_area("2. Paste Student's Answers:", height=150)
        if st.button("✅ Grade & Analyze Performance", use_container_width=True):
            if exam_qs.strip() and student_ans.strip():
                with st.spinner("Grading answers and analyzing weak areas..."):
                    g_prompt = (
                        f"Grade the student's answers according to {active_country} ({curriculum}, {level}) standards. "
                        f"Questions: {exam_qs} | Student Answers: {student_ans}. "
                        "Provide: 1. Question-by-question marking with scores and corrections. "
                        "2. Total Score & Percentage/Grade. 3. Weak Areas Analysis. 4. Targeted Remedial Action Plan."
                    )
                    grade_out = generate_ai_content(g_prompt, "Chief Examiner & Academic Analyst", active_country, curriculum, level, language_pref)
                    save_to_vault(user["email"], f"Exam & Grading ({active_country})", exam_qs[:60], grade_out)
                    st.markdown(grade_out)
                    st.download_button("📥 Download Grading Report (.txt)", data=grade_out, file_name="Exam_Grading_Report.txt")
            else:
                st.warning("Please enter both questions and student answers.")
    else:
        test_topic = st.text_input("Enter Subject/Course and Exam Topic:")
        if st.button("📝 Generate Exam + Marking Scheme", use_container_width=True):
            if test_topic.strip():
                with st.spinner("Generating exam paper and marking scheme..."):
                    t_out = generate_ai_content(
                        f"Generate a complete, standard exam paper (with structured sections) and a detailed Marking Scheme / Answer Key at the end on: {test_topic}",
                        "National/University Exam Setter",
                        active_country, curriculum, level, language_pref
                    )
                    save_to_vault(user["email"], f"Exam & Grading ({active_country})", test_topic, t_out)
                    st.markdown(t_out)
                    st.download_button("📥 Download Exam Paper (.txt)", data=t_out, file_name="Practice_Exam.txt")

with t4:
    st.subheader("📚 AI Digital Learning Library (Notes, Diagrams & In-App YouTube Practicals)")
    lib_topic = st.text_input("Search any subject, topic, lab practical, or project:", key="lib_in")
    if st.button("🔎 Generate Notes, Diagrams & YouTube Practicals", key="lib_btn", use_container_width=True):
        if lib_topic.strip():
            with st.spinner("Google AI is gathering notes, diagrams, and YouTube practical videos..."):
                notes_out = generate_ai_content(
                    f"Provide comprehensive digital textbook/lecture notes, local real-world examples for {active_country}, key formulas/definitions, and practice exercises on: {lib_topic}",
                    "Digital Textbook & Curriculum Author",
                    active_country, curriculum, level, language_pref
                )
                save_to_vault(user["email"], f"Digital Library ({active_country})", lib_topic, notes_out)
                st.markdown(notes_out)
                st.download_button("📥 Download Notes (.txt)", data=notes_out, file_name=f"{lib_topic[:25]}_Notes.txt")

                imgs = fetch_topic_diagrams(lib_topic, max_imgs=3)
                if imgs:
                    st.markdown(f"#### 🖼️ Diagrams & Illustrations: {lib_topic}")
                    cols = st.columns(len(imgs))
                    for i, im in enumerate(imgs):
                        with cols[i]:
                            st.image(im["image"], caption=im.get("title", lib_topic)[:50], use_container_width=True)

                st.markdown(f"#### 🎬 Practicals & Video Lectures ({lib_topic})")
                vids = fetch_youtube_videos(f"{lib_topic} {level}", max_vids=2)
                if vids:
                    v_cols = st.columns(len(vids))
                    for idx, (v_title, v_url) in enumerate(vids):
                        with v_cols[idx]:
                            st.caption(v_title)
                            st.video(v_url)
                yt_search_url = f"https://youtube.com{urllib.parse.quote(lib_topic + ' practical experiment lecture')}"
                st.markdown(f"🔗 [Watch More Practical Videos on YouTube]({yt_search_url})")
        else:
            st.warning("Please enter a topic to search.")

    with st.expander("☁️ Saved Cloud Library (Neon Database Vault)"):
        saved_items = fetch_vault(user["email"])
        if saved_items:
            for item_id, pillar, top, cont, dt in saved_items:
                with st.expander(f"#{item_id} | [{pillar}] {top} ({str(dt)[:16]})"):
                    st.markdown(cont)
        else:
            st.info("No saved items yet. Everything you generate is saved here automatically.")

with t5:
    st.subheader("🧭 AI Career Guidance (Pathways, University Courses & Careers)")
    c_subjects = st.text_input("Strongest or Favorite Subjects / Courses:")
    c_interests = st.text_input("Personal Interests, Talents, or Dream Career:")
    if st.button("🎯 Get Country-Specific Career & Course Guidance", use_container_width=True):
        if c_subjects.strip() or c_interests.strip():
            with st.spinner("Career Counselor is analyzing pathways and university requirements..."):
                c_prompt = (
                    f"Provide comprehensive Career & Academic Guidance tailored specifically to {active_country} ({curriculum}, current level: {level}). "
                    f"Strong Subjects: {c_subjects} | Interests/Goals: {c_interests}. "
                    "Include: 1. Recommended Secondary/High School Subject Combinations or Pathways (e.g., STEM, Humanities, Arts, or CBC Pathways). "
                    f"2. Recommended University Degrees, Diplomas, and TVET Courses in {active_country} & globally (including national admission requirements like KUCCPS, JAMB, UCAS, SAT, Gaokao, etc. where applicable). "
                    "3. High-demand Career Paths, industry outlook, and practical skills to start building today."
                )
                c_out = generate_ai_content(c_prompt, "Senior Academic & Career Counselor", active_country, curriculum, level, language_pref)
                save_to_vault(user["email"], f"Career Guidance ({active_country})", f"{c_subjects} - {c_interests}"[:60], c_out)
                st.markdown(c_out)
                st.download_button("📥 Download Career Guide (.txt)", data=c_out, file_name="Career_Guidance.txt")
        else:
            st.warning("Please enter your subjects or career interests first.")
with t6:
    st.subheader("🛡️ School & System Admin Dashboard (Live Neon Analytics)")
    conn = get_db()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM school_users")
                total_users = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM school_vault")
                total_works = cur.fetchone()[0]
                cur.execute("SELECT role, COUNT(*) FROM school_users GROUP BY role")
                role_counts = cur.fetchall()
                cur.execute("SELECT pillar, COUNT(*) FROM school_vault GROUP BY pillar ORDER BY COUNT(*) DESC")
                pillar_counts = cur.fetchall()
                cur.execute("SELECT full_name, email, role, created_at FROM school_users ORDER BY id DESC LIMIT 15")
                recent_users = cur.fetchall()
            conn.close()

            c1, c2 = st.columns(2)
            c1.metric("👥 Jumla ya Watumiaji (Total Users)", total_users)
            c2.metric("📚 Kazi Zilizotengenezwa (Generated Works)", total_works)

            st.markdown("#### 📊 Mgawanyo wa Watumiaji (Users by Role)")
            for r_name, r_cnt in role_counts:
                st.write(f"- **{r_name}:** {r_cnt}")

            st.markdown("#### 📈 Matumizi ya Nguzo 5 (Usage by Pillar)")
            for p_name, p_cnt in pillar_counts:
                st.write(f"- **{p_name}:** {p_cnt} kazi")

            with st.expander("📋 Orodha ya Watumiaji Waliosajiliwa Hivi Karibuni"):
                for u_name, u_mail, u_role, u_dt in recent_users:
                    st.write(f"👤 **{u_name}** ({u_role}) — `{u_mail}` | {str(u_dt)[:16]}")
        except Exception as e:
            conn.close()
            st.error(f"Hitilafu kusoma takwimu: {e}")
    else:
        st.warning("Database haijaunganishwa.")
        
                    

    
