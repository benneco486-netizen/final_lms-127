import streamlit as st
import os
from dotenv import load_dotenv

# Load .env for local dev; Streamlit Cloud uses st.secrets
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="AI-Destekli Akıllı LMS",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Import local modules directly (no FastAPI needed) ──────────────────────────
from database import get_db, init_db, hash_password, verify_password, SessionLocal
from ai_service import AIService
import models

# ── Bootstrap DB on cold start ─────────────────────────────────────────────────
init_db()

# ── Helper: get secret (Streamlit Cloud secrets first, then .env) ──────────────
def get_secret(key: str, fallback: str = None):
    try:
        return st.secrets[key]
    except Exception:
        return os.getenv(key, fallback)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .title-card {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
        padding: 30px;
        border-radius: 16px;
        color: white;
        margin-bottom: 25px;
        box-shadow: 0 10px 25px -5px rgba(59,130,246,0.3);
        border: 1px solid rgba(255,255,255,0.1);
    }
    .title-card h1 { margin:0; font-weight:800; font-size:2.2rem; }
    .title-card p  { margin:8px 0 0 0; font-size:1rem; opacity:.9; }

    .custom-card {
        background: rgba(30,41,59,0.6);
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 16px;
        backdrop-filter: blur(8px);
        color: #e2e8f0;
    }
    .role-badge {
        display:inline-block; padding:3px 12px; border-radius:9999px;
        font-size:.82rem; font-weight:700; text-transform:uppercase; margin-bottom:8px;
    }
    .badge-admin   { background:rgba(239,68,68,.18); color:#ef4444; border:1px solid rgba(239,68,68,.3); }
    .badge-student { background:rgba(16,185,129,.18); color:#10b981; border:1px solid rgba(16,185,129,.3); }
    .divider { height:1px; background:linear-gradient(90deg,transparent,rgba(255,255,255,.1),transparent); margin:16px 0; }
</style>
""", unsafe_allow_html=True)

# ── Session State ──────────────────────────────────────────────────────────────
for key, val in [("user", None), ("selected_course", None), ("selected_lesson", None)]:
    if key not in st.session_state:
        st.session_state[key] = val

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Yapay Zeka Ayarları")
    ai_provider = st.selectbox("AI Model Sağlayıcısı", ["Groq", "Gemini"])
    api_key_placeholder = "GEMINI_API_KEY" if ai_provider == "Gemini" else "GROQ_API_KEY"
    user_api_key = st.text_input(
        f"{ai_provider} API Anahtarı",
        type="password",
        placeholder=f"Bırakın — .env / Streamlit Secrets'tan otomatik okunur"
    )
    if not user_api_key:
        env_key = get_secret(f"{ai_provider.upper()}_API_KEY")
        effective_key = env_key if env_key and "your_" not in env_key else None
        if effective_key:
            st.success(f"✅ {ai_provider} API anahtarı yapılandırıldı.")
        else:
            st.caption("ℹ️ Anahtar bulunamadı — Simülasyon modunda çalışır.")
    else:
        effective_key = user_api_key
        st.success("✅ Özel API anahtarı algılandı.")

    st.markdown("<div class='divider'></div>", unsafe_allow_html=True)

    if st.session_state.user:
        role_class = "badge-admin" if st.session_state.user["role"] == "admin" else "badge-student"
        role_label = "ÖĞRETMEN / YÖNETİCİ" if st.session_state.user["role"] == "admin" else "ÖĞRENCİ"
        st.markdown("### 👤 Kullanıcı Profili")
        st.markdown(f"<span class='role-badge {role_class}'>{role_label}</span>", unsafe_allow_html=True)
        st.markdown(f"**Kullanıcı:** {st.session_state.user['username']}")
        st.markdown(f"**E-posta:** {st.session_state.user['email']}")
        if st.button("🚪 Oturumu Kapat", use_container_width=True):
            st.session_state.user = None
            st.session_state.selected_course = None
            st.session_state.selected_lesson = None
            st.rerun()
    else:
        st.markdown("🔒 Lütfen giriş yapın veya kayıt olun.")

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class='title-card'>
    <h1>🎓 AI-Destekli Akıllı Öğrenim Yönetim Sistemi (LMS)</h1>
    <p>Kursları yönetin · Ders içeriklerini AI ile özetleyin · Öğrenci yazılarını AI ile değerlendirin</p>
</div>
""", unsafe_allow_html=True)

# ── DB helper ─────────────────────────────────────────────────────────────────
def db():
    return SessionLocal()

# ══════════════════════════════════════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.user:
    st.markdown("### 🔑 Devam etmek için Giriş Yapın veya Kayıt Olun")
    tab_login, tab_register = st.tabs(["🔑 Giriş Yap", "📝 Kayıt Ol"])

    with tab_login:
        col1, _ = st.columns(2)
        with col1:
            lu = st.text_input("Kullanıcı Adı", key="l_usr")
            lp = st.text_input("Şifre", type="password", key="l_pwd")
            if st.button("Giriş Yap", key="btn_login"):
                if lu and lp:
                    session = db()
                    try:
                        usr = session.query(models.User).filter(models.User.username == lu).first()
                        if usr and verify_password(lp, usr.hashed_password):
                            st.session_state.user = {"id": usr.id, "username": usr.username,
                                                     "email": usr.email, "role": usr.role}
                            st.success("Giriş başarılı!")
                            st.rerun()
                        else:
                            st.error("Kullanıcı adı veya şifre hatalı.")
                    finally:
                        session.close()
                else:
                    st.warning("Lütfen tüm alanları doldurun.")

    with tab_register:
        col1, _ = st.columns(2)
        with col1:
            ru = st.text_input("Kullanıcı Adı", key="r_usr")
            re = st.text_input("E-posta", key="r_email")
            rp = st.text_input("Şifre", type="password", key="r_pwd")
            rr = st.selectbox("Hesap Türü", ["Öğrenci", "Öğretmen / Yönetici"])
            if st.button("Kayıt Ol", key="btn_reg"):
                if ru and re and rp:
                    session = db()
                    try:
                        if session.query(models.User).filter(models.User.username == ru).first():
                            st.error("Bu kullanıcı adı zaten alınmış.")
                        elif session.query(models.User).filter(models.User.email == re).first():
                            st.error("Bu e-posta zaten kullanımda.")
                        else:
                            role = "admin" if rr == "Öğretmen / Yönetici" else "student"
                            new_u = models.User(username=ru, email=re,
                                                hashed_password=hash_password(rp), role=role)
                            session.add(new_u)
                            session.commit()
                            st.success("Kayıt başarılı! Giriş sekmesinden oturum açın.")
                    finally:
                        session.close()
                else:
                    st.warning("Lütfen tüm alanları doldurun.")

# ══════════════════════════════════════════════════════════════════════════════
# MAIN DASHBOARD (logged in)
# ══════════════════════════════════════════════════════════════════════════════
else:
    tab1, tab2, tab3, tab4 = st.tabs([
        "📚 Kurslar & Dersler",
        "⚡ AI Metin Özetleyici",
        "📝 AI Yazı Analizi",
        "📊 Analiz Geçmişi"
    ])

    # ── TAB 1 ──────────────────────────────────────────────────────────────────
    with tab1:
        st.markdown("### 📚 Eğitim Kataloğu")
        session = db()
        try:
            courses = session.query(models.Course).all()
            courses_data = [{"id": c.id, "title": c.title, "description": c.description,
                             "instructor_id": c.instructor_id} for c in courses]
        finally:
            session.close()

        col_left, col_right = st.columns([1, 2])

        with col_left:
            if st.session_state.user["role"] == "admin":
                st.markdown("#### ➕ Yeni Kurs Ekle")
                with st.form("create_course_form"):
                    nc_title = st.text_input("Kurs Başlığı")
                    nc_desc  = st.text_area("Kurs Açıklaması")
                    if st.form_submit_button("Kursu Oluştur"):
                        if nc_title:
                            session = db()
                            try:
                                session.add(models.Course(title=nc_title, description=nc_desc,
                                                          instructor_id=st.session_state.user["id"]))
                                session.commit()
                                st.success("Kurs eklendi!")
                                st.rerun()
                            finally:
                                session.close()
                        else:
                            st.warning("Başlık giriniz.")
                st.markdown("<div class='divider'></div>", unsafe_allow_html=True)

            st.markdown("#### Mevcut Kurslar")
            if not courses_data:
                st.info("Henüz kurs bulunmuyor.")
            for c in courses_data:
                st.markdown(f"""<div class='custom-card'>
                    <h4>📘 {c['title']}</h4>
                    <p style='font-size:.9rem'>{c['description'] or 'Açıklama yok.'}</p>
                </div>""", unsafe_allow_html=True)
                if st.button("Seç & İncele", key=f"sel_{c['id']}", use_container_width=True):
                    st.session_state.selected_course = c
                    st.session_state.selected_lesson = None
                    st.rerun()

        with col_right:
            sc = st.session_state.selected_course
            if not sc:
                st.info("Sol menüden bir kurs seçin.")
            else:
                st.markdown(f"### 📘 {sc['title']}")
                st.markdown(f"*{sc['description'] or 'Açıklama yok.'}*")

                is_enrolled = False
                if st.session_state.user["role"] == "student":
                    session = db()
                    try:
                        enr = session.query(models.Enrollment).filter(
                            models.Enrollment.student_id == st.session_state.user["id"],
                            models.Enrollment.course_id == sc["id"]
                        ).first()
                        is_enrolled = enr is not None
                    finally:
                        session.close()

                    if not is_enrolled:
                        st.warning("⚠️ Dersleri görmek için kursa kayıt olun.")
                        if st.button("🚀 Kursa Kayıt Ol", use_container_width=True):
                            session = db()
                            try:
                                session.add(models.Enrollment(
                                    student_id=st.session_state.user["id"], course_id=sc["id"]))
                                session.commit()
                                st.success("Kursa kaydınız gerçekleşti!")
                                st.rerun()
                            finally:
                                session.close()
                    else:
                        st.success("✅ Bu kursa kayıtlısınız.")

                if st.session_state.user["role"] == "admin" or is_enrolled:
                    session = db()
                    try:
                        lessons = session.query(models.Lesson).filter(
                            models.Lesson.course_id == sc["id"]).all()
                        lessons_data = [{"id": l.id, "title": l.title, "content": l.content}
                                        for l in lessons]
                    finally:
                        session.close()

                    cl, cr = st.columns([1, 2])
                    with cl:
                        if st.session_state.user["role"] == "admin":
                            st.markdown("#### ➕ Yeni Ders Ekle")
                            with st.form("create_lesson_form"):
                                nl_title   = st.text_input("Ders Başlığı")
                                nl_content = st.text_area("Ders İçeriği")
                                if st.form_submit_button("Dersi Ekle"):
                                    if nl_title:
                                        session = db()
                                        try:
                                            session.add(models.Lesson(
                                                title=nl_title, content=nl_content,
                                                course_id=sc["id"]))
                                            session.commit()
                                            st.success("Ders eklendi!")
                                            st.rerun()
                                        finally:
                                            session.close()
                                    else:
                                        st.warning("Başlık gerekli.")
                            st.markdown("<div class='divider'></div>", unsafe_allow_html=True)

                        st.markdown("#### Ders Listesi")
                        for les in lessons_data:
                            if st.button(les["title"], key=f"les_{les['id']}", use_container_width=True):
                                st.session_state.selected_lesson = les
                                st.rerun()

                    with cr:
                        sl = st.session_state.selected_lesson
                        if not sl:
                            st.info("Ders seçin.")
                        else:
                            st.markdown(f"### 📖 {sl['title']}")
                            st.markdown(f"<div class='custom-card'>{sl['content']}</div>",
                                        unsafe_allow_html=True)
                            if st.button("⚡ Bu Dersi AI ile Özetle", use_container_width=True):
                                with st.spinner("AI özeti hazırlıyor..."):
                                    summary = AIService.summarize(
                                        sl["content"], ai_provider, effective_key)
                                    st.session_state.quick_summary = summary
                                st.success("Özet hazır! 'AI Metin Özetleyici' sekmesine gidin.")

    # ── TAB 2 ──────────────────────────────────────────────────────────────────
    with tab2:
        st.markdown("### ⚡ AI Metin Özetleyici")
        preset = st.session_state.get("quick_summary", "")
        if preset:
            st.info("💡 Ders özeti hazır:")
            st.markdown(preset)
            if st.button("Özeti Temizle"):
                st.session_state.quick_summary = ""
                st.rerun()
            st.markdown("---")

        sum_text = st.text_area("Özetlenecek Metin", height=220,
                                placeholder="Metin buraya yapıştırın...")
        if st.button("Özeti Oluştur"):
            if sum_text.strip():
                with st.spinner("Özet hazırlanıyor..."):
                    result = AIService.summarize(sum_text, ai_provider, effective_key)
                st.markdown("#### 📋 Özet")
                st.info(result)
            else:
                st.warning("Lütfen metin girin.")

    # ── TAB 3 ──────────────────────────────────────────────────────────────────
    with tab3:
        st.markdown("### 📝 AI Öğrenci Yazısı Analizi")
        linked_lesson_id = None
        if st.session_state.selected_course:
            session = db()
            try:
                les_list = session.query(models.Lesson).filter(
                    models.Lesson.course_id == st.session_state.selected_course["id"]).all()
                les_opts = {l.title: l.id for l in les_list}
            finally:
                session.close()
            if les_opts:
                sel = st.selectbox("Hangi ders ödevi?",
                                   ["Genel / Bağımsız"] + list(les_opts.keys()))
                if sel != "Genel / Bağımsız":
                    linked_lesson_id = les_opts[sel]

        student_text = st.text_area("Yazınız", height=280,
                                    placeholder="Kompozisyon veya ödev metninizi buraya yazın...")
        if st.button("Yazıyı Analiz Et"):
            if student_text.strip():
                with st.spinner("Analiz ediliyor..."):
                    result = AIService.analyze_text(student_text, ai_provider, effective_key)
                # Save to history
                session = db()
                try:
                    session.add(models.AIAnalysis(
                        student_id=st.session_state.user["id"],
                        lesson_id=linked_lesson_id,
                        input_text=student_text,
                        analysis_result=result,
                        analysis_type="text-analysis"
                    ))
                    session.commit()
                except Exception:
                    session.rollback()
                finally:
                    session.close()
                st.success("Analiz tamamlandı ve geçmişe kaydedildi!")
                st.markdown("### 📊 Analiz Raporu")
                st.markdown(result)
            else:
                st.warning("Lütfen metin girin.")

    # ── TAB 4 ──────────────────────────────────────────────────────────────────
    with tab4:
        st.markdown("### 📊 Analiz Geçmişi")
        session = db()
        try:
            history = session.query(models.AIAnalysis).filter(
                models.AIAnalysis.student_id == st.session_state.user["id"]
            ).order_by(models.AIAnalysis.created_at.desc()).all()

            if not history:
                st.info("Henüz analiz kaydınız bulunmuyor.")
            for i, item in enumerate(history):
                lesson_title = "Genel"
                if item.lesson_id:
                    les = session.query(models.Lesson).filter(
                        models.Lesson.id == item.lesson_id).first()
                    if les:
                        lesson_title = les.title
                label = f"📌 {lesson_title} — {item.created_at.strftime('%Y-%m-%d %H:%M')}"
                with st.expander(label):
                    st.text_area("Gönderilen Metin", value=item.input_text,
                                 height=100, disabled=True, key=f"hi_{i}")
                    st.markdown(item.analysis_result)
        finally:
            session.close()
