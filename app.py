import streamlit as st
import json
import sqlite3
import pandas as pd
import plotly.express as px
import time
from core.ai_engine import extract_text_from_pdf, generate_educational_content, grade_short_answer
from core.database import init_db, save_lesson_and_quiz, get_connection

# Initialize database mapping sequences
init_db()

# --- BROWSER CONFIGURATION ---
st.set_page_config(
    page_title="EduMind AI Hub", 
    page_icon=None,  
    layout="wide", 
    initial_sidebar_state="collapsed"
)

ADMIN_PASSWORD = "EDUMIND123"

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "form_submitted" not in st.session_state:
    st.session_state.form_submitted = {}
if "last_checked_answers" not in st.session_state:
    st.session_state.last_checked_answers = {}


# --- LAVENDER GLASSMORPHISM DESIGN SYSTEM ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        :root {
            --primary: #7c3aed;
            --primary-light: #8b5cf6;
            --primary-lighter: #a78bfa;
            --primary-soft: rgba(124,58,237,0.07);
            --primary-border: rgba(124,58,237,0.18);
            --primary-glow: rgba(124,58,237,0.10);
            --glass: rgba(255,255,255,0.55);
            --glass-strong: rgba(255,255,255,0.72);
            --glass-border: rgba(255,255,255,0.65);
            --text-heading: #1e1b4b;
            --text-body: #374151;
            --text-muted: #6b7280;
            --text-light: #9ca3af;
            --success: #059669;
            --error: #dc2626;
            --radius-lg: 18px;
            --radius: 14px;
            --radius-sm: 10px;
            --radius-xs: 6px;
            --blur: blur(20px) saturate(180%);
            --blur-light: blur(12px) saturate(150%);
            --shadow-xs: 0 2px 8px rgba(124,58,237,0.03);
            --shadow-sm: 0 4px 16px rgba(124,58,237,0.05);
            --shadow: 0 8px 32px rgba(124,58,237,0.07);
            --shadow-lg: 0 16px 48px rgba(124,58,237,0.11);
            --ease: cubic-bezier(0.4,0,0.2,1);
        }

        /* ====== GLOBAL ====== */
        ::selection { background: rgba(124,58,237,0.18); color: var(--text-heading); }

        .stApp {
            font-family: 'Inter', sans-serif !important;
            color: var(--text-body) !important;
            background: linear-gradient(135deg,#f5f0ff 0%,#ede9fe 30%,#e0e7ff 60%,#fce7f3 100%);
            background-size: 400% 400%;
            animation: bg_drift 30s ease infinite;
            min-height: 100vh;
        }
        @keyframes bg_drift {
            0%,100% { background-position: 0% 50%; }
            50%     { background-position: 100% 50%; }
        }

        .stApp > header { background: transparent !important; }
        .block-container { max-width: 1400px !important; padding-top: 2rem !important; }

        /* decorative ambient orbs */
        .stApp::before {
            content: '';
            position: fixed; inset: 0;
            background:
                radial-gradient(ellipse 600px 600px at 12% 18%, rgba(139,92,246,0.09), transparent 70%),
                radial-gradient(ellipse 500px 500px at 88% 55%, rgba(236,72,153,0.06), transparent 70%),
                radial-gradient(ellipse 450px 450px at 45% 85%, rgba(59,130,246,0.05), transparent 70%);
            pointer-events: none;
            z-index: 0;
        }

        /* ====== NAVBAR ====== */
        .app-navbar {
            display: flex; align-items: center; justify-content: space-between;
            padding: 20px 32px;
            background: var(--glass-strong);
            backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
            border: 1px solid var(--glass-border);
            border-left: 4px solid var(--primary);
            border-radius: var(--radius);
            margin-bottom: 8px;
            box-shadow: var(--shadow);
            transition: transform 0.35s var(--ease), box-shadow 0.35s var(--ease);
        }
        .app-navbar:hover {
            transform: translateY(-1px);
            box-shadow: var(--shadow-lg);
        }
        .navbar-brand {
            font-size: 1.35rem; font-weight: 800;
            color: var(--primary) !important;
            letter-spacing: -0.02em;
        }
        .navbar-tagline {
            font-size: 0.72rem; font-weight: 700;
            letter-spacing: 0.06em;
            color: var(--primary) !important;
            text-transform: uppercase;
            background: var(--primary-soft);
            border: 1px solid var(--primary-border);
            padding: 6px 16px;
            border-radius: 20px;
        }

        /* ====== GRADIENT LINE ====== */
        .gradient-line {
            height: 3px;
            background: linear-gradient(90deg, var(--primary), var(--primary-lighter), #ec4899, var(--primary-lighter), var(--primary));
            background-size: 200% auto;
            border-radius: 2px;
            margin-bottom: 28px;
            animation: line_flow 4s linear infinite;
            opacity: 0.55;
        }
        @keyframes line_flow {
            to { background-position: 200% center; }
        }

        /* ====== HERO ====== */
        .animated-hero {
            text-align: center;
            background: var(--glass);
            backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
            border: 1px solid var(--glass-border);
            border-radius: var(--radius-lg);
            padding: 56px 24px 44px;
            margin-bottom: 32px;
            box-shadow: var(--shadow);
            position: relative; overflow: hidden;
        }
        .animated-hero::before {
            content: ''; position: absolute; inset: 0;
            background: linear-gradient(135deg, rgba(139,92,246,0.04) 0%, transparent 50%, rgba(236,72,153,0.03) 100%);
            pointer-events: none;
        }
        .animated-hero h1 {
            font-size: 2rem; font-weight: 800; margin: 0;
            letter-spacing: -0.02em;
            color: var(--text-heading);
            display: inline-flex; justify-content: center; align-items: center;
            flex-wrap: wrap; line-height: 1.45;
            position: relative; z-index: 1;
        }
        .text-prefix {
            margin-right: 10px;
            opacity: 0.65; font-weight: 600;
        }
        .smooth-word-scroller {
            display: inline-grid;
            grid-template-columns: 1fr;
            grid-template-rows: 1fr;
            color: var(--primary);
        }
        .smooth-word-scroller span {
            grid-column-start: 1; grid-row-start: 1;
            opacity: 0;
            animation: elegant_fade 45s infinite ease-in-out;
            will-change: opacity, transform;
        }
        .smooth-word-scroller span:nth-child(1)  { animation-delay:  0s; }
        .smooth-word-scroller span:nth-child(2)  { animation-delay:  3s; }
        .smooth-word-scroller span:nth-child(3)  { animation-delay:  6s; }
        .smooth-word-scroller span:nth-child(4)  { animation-delay:  9s; }
        .smooth-word-scroller span:nth-child(5)  { animation-delay: 12s; }
        .smooth-word-scroller span:nth-child(6)  { animation-delay: 15s; }
        .smooth-word-scroller span:nth-child(7)  { animation-delay: 18s; }
        .smooth-word-scroller span:nth-child(8)  { animation-delay: 21s; }
        .smooth-word-scroller span:nth-child(9)  { animation-delay: 24s; }
        .smooth-word-scroller span:nth-child(10) { animation-delay: 27s; }
        .smooth-word-scroller span:nth-child(11) { animation-delay: 30s; }
        .smooth-word-scroller span:nth-child(12) { animation-delay: 33s; }
        .smooth-word-scroller span:nth-child(13) { animation-delay: 36s; }
        .smooth-word-scroller span:nth-child(14) { animation-delay: 39s; }
        .smooth-word-scroller span:nth-child(15) { animation-delay: 42s; }

        @keyframes elegant_fade {
            0%,2%     { opacity: 0; transform: translateY(10px); filter: blur(4px); }
            4%,6.66%  { opacity: 1; transform: translateY(0);    filter: blur(0);   }
            8.66%,100%{ opacity: 0; transform: translateY(-10px); filter: blur(4px); }
        }

        .hero-sub {
            font-size: 0.88rem; color: var(--text-muted);
            margin-top: 22px; font-weight: 500;
            position: relative; z-index: 1;
            letter-spacing: 0.04em;
        }

        /* ====== GLASS CARDS ====== */
        .executive-card {
            background: var(--glass-strong);
            backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
            border: 1px solid var(--glass-border);
            border-left: 4px solid var(--primary);
            border-radius: var(--radius);
            padding: 28px;
            margin-bottom: 24px;
            box-shadow: var(--shadow);
            transition: transform 0.35s var(--ease), box-shadow 0.35s var(--ease);
        }
        .executive-card:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-lg);
        }
        .question-card {
            background: var(--glass);
            backdrop-filter: var(--blur-light); -webkit-backdrop-filter: var(--blur-light);
            border: 1px solid var(--glass-border);
            border-radius: var(--radius-sm);
            padding: 22px;
            margin-top: 14px; margin-bottom: 10px;
            transition: transform 0.3s var(--ease), box-shadow 0.3s var(--ease), border-color 0.3s var(--ease);
        }
        .question-card:hover {
            border-color: var(--primary-border);
            transform: translateY(-2px);
            box-shadow: 0 6px 24px rgba(124,58,237,0.07);
        }

        /* ====== TABS ====== */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            background: var(--glass);
            backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
            padding: 5px;
            border: 1px solid var(--glass-border);
            border-radius: var(--radius-sm);
            margin-bottom: 28px;
            box-shadow: var(--shadow-xs);
        }
        .stTabs [data-baseweb="tab"] {
            height: 42px;
            background: transparent !important;
            color: var(--text-muted) !important;
            font-weight: 600; font-size: 0.82rem;
            padding: 0 20px;
            border: none !important;
            border-radius: var(--radius-xs) !important;
            transition: all 0.25s var(--ease);
        }
        .stTabs [data-baseweb="tab"]:hover {
            color: var(--primary) !important;
            background: var(--primary-soft) !important;
        }
        .stTabs [aria-selected="true"] {
            color: #fff !important;
            background: linear-gradient(135deg, var(--primary), var(--primary-light)) !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 14px rgba(124,58,237,0.22) !important;
        }
        .stTabs [data-baseweb="tab-highlight"] { background: transparent !important; height: 0 !important; }
        .stTabs [data-baseweb="tab-border"]    { display: none !important; }

        /* ====== RADIO ====== */
        div[data-testid="stRadio"] div[role="radiogroup"] [aria-checked="true"] > div {
            border-color: var(--primary) !important;
            background-color: var(--primary) !important;
            box-shadow: 0 0 0 3px rgba(124,58,237,0.15);
        }

        /* ====== BUTTONS ====== */
        div.stForm [data-testid="stFormSubmitButton"] button {
            background: linear-gradient(135deg, var(--primary), var(--primary-light)) !important;
            color: #fff !important; border: none !important;
            padding: 14px 36px !important;
            border-radius: var(--radius-sm) !important;
            font-weight: 700 !important; font-size: 0.88rem !important;
            text-transform: uppercase !important; letter-spacing: 0.04em !important;
            box-shadow: 0 4px 16px rgba(124,58,237,0.22) !important;
            transition: all 0.3s var(--ease) !important;
        }
        div.stForm [data-testid="stFormSubmitButton"] button:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 28px rgba(124,58,237,0.32) !important;
        }
        button[kind="primary"] {
            background: linear-gradient(135deg, var(--primary), var(--primary-light)) !important;
            color: #fff !important; border: none !important;
            padding: 12px 28px !important;
            border-radius: var(--radius-sm) !important;
            font-weight: 700 !important; font-size: 0.85rem !important;
            letter-spacing: 0.03em !important;
            box-shadow: 0 4px 16px rgba(124,58,237,0.22) !important;
            transition: all 0.3s var(--ease) !important;
        }
        button[kind="primary"]:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 28px rgba(124,58,237,0.32) !important;
        }
        button[kind="secondary"] {
            background: var(--glass) !important;
            color: var(--primary) !important;
            border: 1px solid var(--primary-border) !important;
            border-radius: var(--radius-sm) !important;
            font-weight: 600 !important; font-size: 0.85rem !important;
            backdrop-filter: blur(8px) !important;
            transition: all 0.3s var(--ease) !important;
        }
        button[kind="secondary"]:hover {
            background: var(--primary-soft) !important;
            border-color: var(--primary-lighter) !important;
            transform: translateY(-1px) !important;
            box-shadow: 0 4px 12px rgba(124,58,237,0.10) !important;
        }

        /* ====== POST-SUBMISSION STATES ====== */
        .option-glow-correct {
            background: rgba(5,150,105,0.07) !important;
            border: 1px solid rgba(5,150,105,0.25) !important;
            border-left: 4px solid var(--success) !important;
            padding: 14px 18px; border-radius: var(--radius-xs);
            color: var(--text-body) !important;
            font-weight: 600; margin-top: 8px;
        }
        .option-glow-incorrect {
            background: rgba(220,38,38,0.05) !important;
            border: 1px solid rgba(220,38,38,0.18) !important;
            border-left: 4px solid var(--error) !important;
            padding: 14px 18px; border-radius: var(--radius-xs);
            color: var(--text-body) !important;
            opacity: 0.55; margin-top: 8px;
            text-decoration: line-through;
        }
        .option-glow-neutral {
            background: rgba(0,0,0,0.015);
            border: 1px solid rgba(0,0,0,0.06);
            padding: 14px 18px; border-radius: var(--radius-xs);
            margin-top: 8px; opacity: 0.3;
        }
        .saq-feedback {
            background: var(--glass-strong);
            backdrop-filter: var(--blur-light); -webkit-backdrop-filter: var(--blur-light);
            border: 1px solid var(--glass-border);
            border-left: 4px solid var(--primary-lighter);
            border-radius: var(--radius-sm);
            padding: 18px; margin-top: 14px;
            box-shadow: var(--shadow-sm);
        }

        /* ====== INPUTS ====== */
        .stTextInput input, .stTextArea textarea {
            background: var(--glass-strong) !important;
            border: 1px solid rgba(0,0,0,0.08) !important;
            border-radius: var(--radius-sm) !important;
            color: var(--text-body) !important;
            font-family: 'Inter', sans-serif !important;
            transition: border-color 0.3s var(--ease), box-shadow 0.3s var(--ease) !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: var(--primary-lighter) !important;
            box-shadow: 0 0 0 3px rgba(124,58,237,0.10) !important;
        }
        .stSelectbox > div > div {
            background: var(--glass-strong) !important;
            border: 1px solid rgba(0,0,0,0.08) !important;
            border-radius: var(--radius-sm) !important;
        }
        .stNumberInput input {
            background: var(--glass-strong) !important;
            border: 1px solid rgba(0,0,0,0.08) !important;
            border-radius: var(--radius-sm) !important;
            color: var(--text-body) !important;
        }

        /* ====== METRICS ====== */
        div[data-testid="stMetric"] {
            background: var(--glass-strong) !important;
            backdrop-filter: var(--blur) !important;
            -webkit-backdrop-filter: var(--blur) !important;
            border: 1px solid var(--glass-border) !important;
            border-radius: var(--radius) !important;
            padding: 22px !important;
            box-shadow: var(--shadow-sm) !important;
            transition: transform 0.3s var(--ease), box-shadow 0.3s var(--ease);
        }
        div[data-testid="stMetric"]:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow) !important;
        }
        div[data-testid="stMetric"] label {
            font-size: 0.72rem !important; letter-spacing: 0.04em !important;
            text-transform: uppercase !important; color: var(--text-muted) !important;
            font-weight: 600 !important;
        }
        div[data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: var(--primary) !important; font-weight: 800 !important;
        }

        /* ====== FORM CONTAINER ====== */
        div[data-testid="stForm"] {
            border: 1px solid var(--glass-border) !important;
            border-radius: var(--radius) !important;
            background: var(--glass) !important;
            backdrop-filter: var(--blur-light) !important;
            -webkit-backdrop-filter: var(--blur-light) !important;
            padding: 28px !important;
            box-shadow: var(--shadow-xs) !important;
        }

        /* ====== HEADINGS ====== */
        h1,h2,h3,h4,h5,h6 { color: var(--text-heading) !important; }

        /* ====== MISC ====== */
        .stDataFrame {
            border: 1px solid rgba(0,0,0,0.06) !important;
            border-radius: var(--radius-sm) !important;
            overflow: hidden;
        }
        div[data-testid="stAlert"]     { border-radius: var(--radius-sm) !important; }
        div[data-testid="stAlert"] > div { border-radius: var(--radius-sm) !important; }
        div[data-testid="stFileUploader"] section { border-radius: var(--radius-sm) !important; }
        hr { border-color: rgba(124,58,237,0.08) !important; }
        .stSpinner > div > div { border-top-color: var(--primary) !important; }

        /* ====== SCROLLBAR ====== */
        ::-webkit-scrollbar       { width: 8px; height: 8px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(124,58,237,0.15); border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: rgba(124,58,237,0.3); }
    </style>
""", unsafe_allow_html=True)

# --- GLASSMORPHIC NAVBAR ---
st.markdown("""
    <div class="app-navbar">
        <div class="navbar-brand">EduMind AI</div>
        <div class="navbar-tagline">Premium Learning Platform</div>
    </div>
""", unsafe_allow_html=True)

# --- ANIMATED GRADIENT LINE ---
st.markdown('<div class="gradient-line"></div>', unsafe_allow_html=True)

# --- HERO SECTION WITH SMOOTH ANIMATION ---
st.markdown("""
    <div class="animated-hero">
        <h1>
            <span class="text-prefix">Intelligent System for</span>
            <div class="smooth-word-scroller">
                <span>Automating Curriculum Design</span>
                <span>Engineering Smart Assessments</span>
                <span>Diagnosing Learning Patterns</span>
                <span>Processing PDF Documents</span>
                <span>Generating Hybrid Questions</span>
                <span>Evaluating Student Performance</span>
                <span>Building Adaptive Exams</span>
                <span>Structuring Grading Systems</span>
                <span>Tracking Academic Progress</span>
                <span>Compiling Analytics Reports</span>
                <span>Optimizing Learning Paths</span>
                <span>Analyzing Score Distributions</span>
                <span>Managing Course Modules</span>
                <span>Rendering Dynamic Interfaces</span>
                <span>Streamlining Education</span>
            </div>
        </h1>
        <p class="hero-sub">AI-Powered Assessment &bull; Instant Grading &bull; Performance Analytics</p>
    </div>
""", unsafe_allow_html=True)

def render_login_gateway(unique_suffix):
    col1, _ = st.columns([2, 2])
    with col1:
        st.markdown("#### **INSTRUCTOR AUTHENTICATION REQUIRED**")
        password_input = st.text_input("Enter Gateway Access Password:", type="password", key=f"pwd_input_{unique_suffix}")
        if st.button("VERIFY CREDENTIALS", type="primary", key=f"btn_verify_{unique_suffix}"):
            if password_input == ADMIN_PASSWORD:
                st.session_state.authenticated = True
                st.rerun()
            else: st.error("Access Denied.")

tab1, tab2, tab3 = st.tabs(["STUDENT ASSESSMENT PORTAL", "INSTRUCTOR INTERFACE", "ANALYTICS & PERFORMANCE METRICS"])

# =====================================================================
# TAB 1: STUDENT PORTAL 
# =====================================================================
with tab1:
    st.markdown("### **STUDENT TERMINAL AND ASSIGNMENT WORKSPACE**")
    st.markdown("---")
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, topic FROM lessons ORDER BY created_at DESC")
    lessons = cursor.fetchall()
    
    if not lessons:
        st.info("System Notification: No active assessment packages deployed.")
        conn.close()
    else:
        col_select, _ = st.columns([2, 2])
        with col_select:
            lesson_options = {row['topic']: row['id'] for row in lessons}
            selected_topic = st.selectbox("Select Target Assignment Module:", list(lesson_options.keys()))
            selected_id = lesson_options[selected_topic]
            
        cursor.execute("SELECT * FROM lessons WHERE id = ?", (selected_id,))
        lesson_row = cursor.fetchone()
        
        st.markdown(f"""
            <div class="executive-card">
                <h4 style="margin: 0 0 6px 0; font-weight: 700;">{lesson_row['topic']}</h4>
                <p style="margin: 0; line-height: 1.6; font-size: 0.95rem;"><b>Module Summary:</b> {lesson_row['summary']}</p>
            </div>
        """, unsafe_allow_html=True)
        
        cursor.execute("SELECT * FROM quizzes WHERE lesson_id = ?", (selected_id,))
        questions = cursor.fetchall()
        
        max_possible_score = 0
        for q in questions:
            available_keys = list(q.keys())
            if 'type' in available_keys and q['type'] == 'Short':
                max_possible_score += 2
            else:
                max_possible_score += 1
        
        has_submitted = st.session_state.form_submitted.get(selected_id, False)
        saved_replies = st.session_state.last_checked_answers.get(selected_id, {})
        
        with st.form(key=f"assessment_form_{selected_id}"):
            col_name, _ = st.columns([2, 2])
            with col_name:
                student_name = st.text_input("Candidate Full Name Registration:", placeholder="")
            
            st.markdown("<hr style='opacity: 0.1; margin: 24px 0;'>", unsafe_allow_html=True)
            user_answers = {}
            saq_feedback_elements = {}
            
            for idx, q in enumerate(questions):
                available_keys = list(q.keys())
                q_type = q['type'] if 'type' in available_keys else 'MCQ'
                mark_label = "2 Marks" if q_type == 'Short' else "1 Mark"
                
                st.markdown(f"""
                    <div class="question-card">
                        <span style='color: #7c3aed; font-weight: 700; font-size: 0.8rem; text-transform: uppercase;'>Question {idx+1} ({q_type} — {mark_label})</span>
                        <p style='margin: 4px 0 0 0; font-size: 1.05rem; font-weight: 600;'>{q['question']}</p>
                    </div>
                """, unsafe_allow_html=True)
                
                if q_type == 'MCQ':
                    options_list = json.loads(q['options'])
                    
                    if has_submitted:
                        student_pick = saved_replies.get(q['id'], None)
                        correct_pick = q['correct_answer']
                        
                        for option in options_list:
                            if option == correct_pick:
                                st.markdown(f'<div class="option-glow-correct">[Correct Choice] {option}</div>', unsafe_allow_html=True)
                            elif option == student_pick and student_pick != correct_pick:
                                st.markdown(f'<div class="option-glow-incorrect">[Your Choice] {option}</div>', unsafe_allow_html=True)
                            else:
                                st.markdown(f'<div class="option-glow-neutral">{option}</div>', unsafe_allow_html=True)
                        st.markdown("<br>", unsafe_allow_html=True)
                        user_answers[q['id']] = student_pick
                    else:
                        user_answers[q['id']] = st.radio(
                            "Choices:", options_list, index=None, key=f"q_{q['id']}", label_visibility="collapsed"
                        )
                else:
                    if has_submitted:
                        student_text = saved_replies.get(q['id'], "")
                        st.text_area("Your Response Input:", value=student_text, disabled=True, key=f"disp_saq_{q['id']}")
                        user_answers[q['id']] = student_text
                    else:
                        user_answers[q['id']] = st.text_area(
                            "Provide explanation input:", key=f"q_{q['id']}", placeholder="Write concise answer response text here..."
                        )
                st.markdown("<br>", unsafe_allow_html=True)
                
            st.markdown("<br>", unsafe_allow_html=True)
            submit_button = st.form_submit_button(label="SUBMIT ASSESSMENT FOR VERIFICATION", type="primary", disabled=has_submitted)
            
            if submit_button:
                if not student_name.strip():
                    st.warning("Validation Warning: Candidate name field required.")
                elif any(ans is None or (isinstance(ans, str) and not ans.strip()) for ans in user_answers.values()):
                    st.error("Validation Error: Uncompleted answers detected.")
                else:
                    total_earned = 0
                    st.session_state.last_checked_answers[selected_id] = user_answers
                    
                    with st.spinner("AI Engine calculating evaluation vectors..."):
                        for q in questions:
                            available_keys = list(q.keys())
                            q_type = q['type'] if 'type' in available_keys else 'MCQ'
                            
                            if q_type == 'MCQ':
                                if user_answers[q['id']] == q['correct_answer']:
                                    total_earned += 1
                            else:
                                time.sleep(1) 
                                res = grade_short_answer(q['question'], q['correct_answer'], user_answers[q['id']])
                                total_earned += res['score']
                                saq_feedback_elements[q['id']] = (res['score'], res['feedback'])
                                
                    cursor.execute(
                        "INSERT INTO student_scores (student_name, lesson_id, score, total_questions) VALUES (?, ?, ?, ?)",
                        (student_name, selected_id, total_earned, max_possible_score)
                    )
                    conn.commit()
                    
                    st.session_state.form_submitted[selected_id] = True
                    st.session_state[f"saq_feed_log_{selected_id}"] = saq_feedback_elements
                    st.rerun()
                    
        if has_submitted:
            saved_scores_conn = get_connection()
            s_cursor = saved_scores_conn.cursor()
            s_cursor.execute("SELECT score FROM student_scores WHERE student_name = ? AND lesson_id = ? ORDER BY timestamp DESC", (student_name, selected_id))
            score_row = s_cursor.fetchone()
            saved_scores_conn.close()
            
            earned_marks = score_row[0] if score_row else 0
            pct = (earned_marks / max_possible_score) * 100
            st.success(f"Verification Success. Final Earned Grade: {earned_marks}/{max_possible_score} ({pct:.1f}%)")
            
            feed_log = st.session_state.get(f"saq_feed_log_{selected_id}", {})
            if feed_log:
                st.markdown("#### **DESCRIPTIVE SAQ EVALUATION MATRIX:**")
                for q in questions:
                    if q['id'] in feed_log:
                        score, explanation = feed_log[q['id']]
                        st.markdown(f"""
                            <div class="saq-feedback">
                                <b>Query: {q['question']}</b><br>
                                <span style="color:#7c3aed; font-weight:700;">Score Awarded: {score}/2 Marks</span><br>
                                <i>AI Evaluation: {explanation}</i>
                            </div>
                        """, unsafe_allow_html=True)
                        
            if st.button("RESET TERMINAL AND CLEAR RUNS"):
                st.session_state.form_submitted[selected_id] = False
                if selected_id in st.session_state.last_checked_answers:
                    del st.session_state.last_checked_answers[selected_id]
                st.rerun()
        conn.close()

# =====================================================================
# TAB 2: INSTRUCTOR INTERFACE 
# =====================================================================
with tab2:
    if not st.session_state.authenticated:
        render_login_gateway("instructor_tab")
    else:
        col_out, _ = st.columns([6, 1])
        with col_out: st.markdown("### **DOCUMENT INGESTION AND PIPELINE EXECUTION**")
        with _:
            if st.button("LOCK INTERFACE", key="logout_t2"):
                st.session_state.authenticated = False
                st.rerun()
        st.markdown("---")
        
        st.markdown("##### **EXAMINATION WEIGHT MATRIX SPECIFICATION**")
        c1, c2 = st.columns(2)
        with c1:
            mcq_input = st.number_input("Target MCQ Quantity (Max 20):", min_value=0, max_value=20, value=5, step=1)
        with c2:
            saq_input = st.number_input("Target SAQ Quantity (Max 10):", min_value=0, max_value=10, value=3, step=1)
            
        calculated_full_marks = (mcq_input * 1) + (saq_input * 2)
        combined_total_q = mcq_input + saq_input
        
        if combined_total_q == 0:
            st.warning("Configuration Boundary Alert: Combined fields cannot equal zero.")
        else:
            st.info(f"Verified Blueprint Layout: Total items: {combined_total_q} | Target Exam Full Marks: {calculated_full_marks} Marks.")
            uploaded_file = st.file_uploader("Select Source Document (PDF Format)")
            
            if uploaded_file is not None:
                temp_path = "data/temp_uploaded.pdf"
                with open(temp_path, "wb") as f: f.write(uploaded_file.getbuffer())
                
                if st.button("EXECUTE AI ANALYSIS", type="primary"):
                    with st.spinner("AI parsing document nodes..."):
                        try:
                            text = extract_text_from_pdf(temp_path)
                            content = generate_educational_content(text, mcq_input, saq_input)
                            lesson_id = save_lesson_and_quiz(content)
                            st.success(f"System Confirmation: Examination compiled. Local ID: {lesson_id}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Processing Failure: {e}")

        st.markdown("<br><br><hr style='opacity:0.1;'>", unsafe_allow_html=True)
        st.markdown("### **ADMINISTRATIVE STORAGE MAINTENANCE**")
        
        m_conn = get_connection()
        m_cursor = m_conn.cursor()
        m_cursor.execute("SELECT id, topic FROM lessons ORDER BY created_at DESC")
        available_modules = m_cursor.fetchall()
        
        if available_modules:
            purge_options = {row['topic']: row['id'] for row in available_modules}
            target_purge_topic = st.selectbox("Select Module Target to Destroy:", list(purge_options.keys()), key="purge_select")
            target_purge_id = purge_options[target_purge_topic]
            
            if st.button("PERMANENTLY PURGE MODULE DATA", type="secondary"):
                m_cursor.execute("DELETE FROM lessons WHERE id = ?", (target_purge_id,))
                m_cursor.execute("DELETE FROM quizzes WHERE lesson_id = ?", (target_purge_id,))
                m_cursor.execute("DELETE FROM student_scores WHERE lesson_id = ?", (target_purge_id,))
                m_conn.commit()
                st.success(f"Storage Updated: Successfully removed records for '{target_purge_topic}'.")
                m_conn.close()
                st.rerun()
        else:
            st.info("No deployed modules stored in database.")
        m_conn.close()

# =====================================================================
# TAB 3: PERFORMANCE METRICS & AUDITING
# =====================================================================
with tab3:
    if not st.session_state.authenticated:
        render_login_gateway("analytics_tab")
    else:
        col_out, _ = st.columns([6, 1])
        with col_out: st.markdown("### **DATA VISUALIZATION AND ACADEMIC PERFORMANCE AUDITING**")
        with _:
            if st.button("LOCK INTERFACE", key="logout_t3"):
                st.session_state.authenticated = False
                st.rerun()
        st.markdown("---")
        
        conn = get_connection()
        query = "SELECT s.student_name, s.score, s.total_questions, s.timestamp, l.topic FROM student_scores s JOIN lessons l ON s.lesson_id = l.id"
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        if df.empty:
            st.info("System Reporting: Metrics engine idle. No entries detected.")
        else:
            df['Percentage (%)'] = (df['score'] / df['total_questions']) * 100
            
            k1, k2, k3 = st.columns(3)
            with k1: st.metric("TOTAL SUBMISSIONS VERIFIED", f"{len(df)} Records")
            with k2: st.metric("MEAN CLASS AVERAGE", f"{df['Percentage (%)'].mean():.1f}%")
            with k3: st.metric("MAXIMUM RECORDED RATING", f"{df['Percentage (%)'].max():.1f}%")
            
            st.markdown("<br>", unsafe_allow_html=True)
            chart_col, data_col = st.columns([11, 9])
            
            with chart_col:
                topic_avg = df.groupby('topic')['Percentage (%)'].mean().reset_index()
                fig_bar = px.bar(topic_avg, x='topic', y='Percentage (%)', color='Percentage (%)', color_continuous_scale=['#ddd6fe', '#8b5cf6', '#5b21b6'])
                fig_bar.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color="#4b5563"), yaxis=dict(range=[0, 100]), coloraxis_showscale=False)
                st.plotly_chart(fig_bar, use_container_width=True)
                
            with data_col:
                st.dataframe(df[['student_name', 'topic', 'score', 'total_questions', 'Percentage (%)']], use_container_width=True, hide_index=True)