import os
import streamlit as st
import requests
import json
import pandas as pd
from io import BytesIO

# ==========================================
# Page Config
# ==========================================
st.set_page_config(
    page_title="AI Resume Parser",
    page_icon="📄",
    layout="wide"
)

# ==========================================
# Custom CSS
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

* { font-family: 'Inter', sans-serif; }

.stApp {
    background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 50%, #cbd5e1 100%);
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
}

section[data-testid="stSidebar"] * {
    color: white !important;
}

.main-header {
    background: white;
    padding: 28px 35px;
    border-radius: 16px;
    box-shadow: 0px 4px 20px rgba(0,0,0,0.08);
    margin-bottom: 24px;
    text-align: center;
}

.main-header h1 { margin: 0 0 6px 0; font-size: 2rem; font-weight: 700; }
.main-header p  { margin: 0; color: #64748b; font-size: 1rem; }

.stButton > button {
    width: 100%;
    height: 52px;
    border-radius: 12px;
    border: none;
    font-size: 17px;
    font-weight: 600;
    color: white;
    background: linear-gradient(90deg, #2563eb, #7c3aed);
    transition: opacity 0.2s;
}
.stButton > button:hover { opacity: 0.88; }

.stDownloadButton > button {
    background: linear-gradient(90deg, #16a34a, #15803d) !important;
    color: white !important;
    border-radius: 10px;
    border: none;
    font-weight: 600;
    width: 100%;
    height: 48px;
}

[data-testid="stFileUploader"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 2px dashed #2563eb;
}

[data-testid="metric-container"] {
    background: white;
    border-radius: 14px;
    padding: 16px;
    box-shadow: 0px 4px 12px rgba(0,0,0,0.07);
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# Sidebar
# ==========================================
with st.sidebar:
    st.title("📄 AI Resume Parser")
    st.markdown("---")
    st.markdown("**Supported Features**")
    st.success("✅ PDF Support")
    st.success("✅ DOCX Support")
    st.success("✅ Batch Upload")
    st.success("✅ MongoDB Storage")
    st.success("✅ Excel Export")
    st.success("✅ AI Parsing (Ollama)")
    st.markdown("---")
    st.info("Upload one or more resumes to extract candidate information automatically using AI.")

# ==========================================
# Header
# ==========================================
st.markdown("""
<div class="main-header">
    <h1>🧠 AI Resume Parser</h1>
    <p>Smart Resume Screening &amp; Candidate Management System</p>
</div>
""", unsafe_allow_html=True)

# ==========================================
# Upload Section
# ==========================================
st.subheader("📂 Upload Resumes")

uploaded_files = st.file_uploader(
    "Select PDF or DOCX resumes",
    type=["pdf", "docx"],
    accept_multiple_files=True,
    help="You can upload multiple resumes at once"
)

# ==========================================
# Processing
# ==========================================
if uploaded_files:
    st.success(f"**{len(uploaded_files)}** file(s) selected and ready to process.")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Uploaded Files", len(uploaded_files))
    with col2:
        st.metric("Ready To Process", len(uploaded_files))
    with col3:
        st.metric("Status", "Pending")

    st.write("")

    if st.button("🚀 Extract All Resumes"):

        all_candidates = []
        failed_files   = []

        progress_bar = st.progress(0)
        status_text  = st.empty()

        for index, uploaded_file in enumerate(uploaded_files):

            status_text.info(f"⏳ Processing: **{uploaded_file.name}** ({index + 1}/{len(uploaded_files)})")

            files = {
                "file": (
                    uploaded_file.name,
                    uploaded_file,
                    uploaded_file.type
                )
            }

            try:
                api_url = os.getenv("API_URL", "http://127.0.0.1:18510")
                response = requests.post(
                    f"{api_url.rstrip('/')}/upload-resume/",
                    files=files,
                    timeout=180
                )

                if response.status_code == 200:
                    data   = response.json()
                    parsed = json.loads(data["parsed_resume"])

                    # Flatten skills
                    skills = []
                    for item in parsed.get("skills", []):
                        if isinstance(item, dict):
                            skills.extend(item.get("names", []) or [item.get("name", "")])
                        else:
                            skills.append(str(item))

                    # Flatten projects
                    projects = []
                    for p in parsed.get("projects", []):
                        if isinstance(p, dict):
                            projects.append(p.get("Project Name", p.get("name", "")))
                        else:
                            projects.append(str(p))

                    # Flatten certifications
                    certs = []
                    for c in parsed.get("certifications", []):
                        if isinstance(c, dict):
                            certs.append(c.get("name", ""))
                        else:
                            certs.append(str(c))

                    all_candidates.append({
                        "File Name":      uploaded_file.name,
                        "Name":           parsed.get("name", ""),
                        "Email":          parsed.get("email", ""),
                        "Phone":          parsed.get("phone", ""),
                        "Location":       parsed.get("location", ""),
                        "LinkedIn":       parsed.get("linkedin", ""),
                        "GitHub":         parsed.get("github", ""),
                        "Skills":         ", ".join(skills),
                        "Education":      str(parsed.get("education", "")),
                        "Experience":     str(parsed.get("experience", "")),
                        "Projects":       ", ".join(projects),
                        "Certifications": ", ".join(certs),
                    })

                else:
                    detail = response.json().get("detail", response.text)
                    st.error(f"❌ **{uploaded_file.name}** failed: {detail}")
                    failed_files.append(uploaded_file.name)

            except requests.exceptions.Timeout:
                st.error(f"⏱️ **{uploaded_file.name}** timed out — Ollama may be slow.")
                failed_files.append(uploaded_file.name)

            except Exception as e:
                st.error(f"❌ **{uploaded_file.name}**: {str(e)}")
                failed_files.append(uploaded_file.name)

            progress_bar.progress((index + 1) / len(uploaded_files))

        status_text.empty()

        # ==========================================
        # Results Metrics
        # ==========================================
        st.divider()
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("✅ Processed", len(all_candidates))
        with col2:
            st.metric("❌ Failed", len(failed_files))
        with col3:
            rate = round((len(all_candidates) / len(uploaded_files)) * 100) if uploaded_files else 0
            st.metric("📊 Success Rate", f"{rate}%")

        # ==========================================
        # Candidate Table + Download
        # ==========================================
        if all_candidates:
            df = pd.DataFrame(all_candidates)

            st.subheader("👥 Candidate Summary")
            st.dataframe(df, use_container_width=True, height=420)

            col_csv, col_excel = st.columns(2)

            with col_csv:
                csv_data = df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="⬇️ Download CSV",
                    data=csv_data,
                    file_name="parsed_candidates.csv",
                    mime="text/csv"
                )

            with col_excel:
                buffer = BytesIO()
                df.to_excel(buffer, index=False, engine="openpyxl")
                st.download_button(
                    label="⬇️ Download Excel",
                    data=buffer.getvalue(),
                    file_name="parsed_candidates.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

        if failed_files:
            with st.expander("⚠️ Failed Files"):
                for f in failed_files:
                    st.write(f"• {f}")

# ==========================================
# Footer
# ==========================================
st.markdown("---")
st.markdown(
    "<center><small>Built with <b>FastAPI + Streamlit + Ollama (llama3.1)</b></small></center>",
    unsafe_allow_html=True
)