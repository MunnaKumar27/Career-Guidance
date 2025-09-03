# =============================
# File: app.py
# A Streamlit career guidance app with free, local AI (FLAN-T5) + rule-based logic
# =============================

import json
from typing import Dict, List, Tuple

import streamlit as st

# --- Optional: local free AI (FLAN-T5) ---
# The first run will download a small model (~120MB). Works offline afterwards.
# If install is missing or the model can't load, the app will gracefully fall back to rule-based results.
try:
    import torch  # noqa: F401
    from transformers import pipeline
    _TRANSFORMERS_AVAILABLE = True
except Exception:
    _TRANSFORMERS_AVAILABLE = False

# ---------------- APP CONFIG ----------------
st.set_page_config(
    page_title="Career Guidance (Free AI)",
    page_icon="🎓",
    layout="wide",
)

# ----------------- STYLES -------------------
CUSTOM_CSS = """
<style>
/***** Global *****/
:root { --card-radius: 18px; }
.block-container { padding-top: 1.2rem; }

/***** Header *****/
h1, h2, h3 { font-weight: 700; }
small.muted { color: #6b7280; }

/***** Cards *****/
.card {
  border-radius: var(--card-radius);
  padding: 1rem 1.2rem;
  box-shadow: 0 8px 20px rgba(0,0,0,0.08);
  border: 1px solid rgba(0,0,0,0.06);
  background: linear-gradient(180deg, #ffffff 0%, #fbfbff 100%);
}
.card h3 { margin: 0 0 .25rem 0; }
.badge {
  display: inline-block; padding: .2rem .6rem; border-radius: 999px;
  font-size: .8rem; border: 1px solid rgba(0,0,0,0.1);
}
.kpill { display:inline-block; margin:.18rem .3rem 0 0; padding:.25rem .55rem; border-radius:999px; font-size:.8rem; background:#eef2ff; }

/***** Footer *****/
.footer { color:#6b7280; font-size:.9rem; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.title("🎓 Career Guidance – Free AI Edition")
st.caption("Answer a few questions. Get tailored career paths with reasoning and a skill roadmap.")

# ----------------- SIDEBAR ------------------
st.sidebar.header("Your Profile")
st.sidebar.write("Fill out details based on your current stage.")

stage = st.sidebar.radio(
    "Where are you in your journey?",
    ["After Class 12", "After Graduation", "Working Professional"],
)

# Common questions across stages
st.sidebar.subheader("Interests & Preferences")
interests = st.sidebar.multiselect(
    "What do you enjoy? (pick a few)",
    [
        "Problem-Solving", "Creativity/Design", "Leadership", "Teaching/Training",
        "Research", "Writing/Communication", "Hands-on/Mechanical", "Working with Data",
        "Working with People", "Working with Code", "Field Work", "Startups/Business"
    ],
)
work_style = st.sidebar.multiselect(
    "Preferred work style",
    ["Office/Hybrid", "Remote", "Field", "Individual Contributor", "Team-Oriented"],
)
values = st.sidebar.multiselect(
    "What matters most?",
    ["High Salary", "Work-Life Balance", "Stability (Govt)", "Impact/Meaning",
     "Learning/Growth", "Creativity", "Freedom/Flexibility"],
)
location_pref = st.sidebar.radio("Location preference", ["India", "Abroad", "Either"], index=2)

st.sidebar.subheader("Family Background")
family_prof = st.sidebar.multiselect(
    "Any family professions?",
    ["Business", "Doctor/Medical", "Engineer/Tech", "Govt Service", "Teaching",
     "Finance/Accounting", "Law", "Arts/Media", "None"],
)
financial_outlook = st.sidebar.radio(
    "Financial context",
    ["Comfortable", "Moderate", "Need Stable/Early Income", "Willing to take risks"],
    index=1,
)

# Stage-specific sections (main area for clarity)
answers: Dict = {
    "stage": stage,
    "interests": interests,
    "work_style": work_style,
    "values": values,
    "location_pref": location_pref,
    "family_prof": family_prof,
    "financial_outlook": financial_outlook,
}

if stage == "After Class 12":
    st.header("📘 Student – After Class 12")
    col1, col2 = st.columns(2)
    with col1:
        stream = st.selectbox("Your stream", ["Science", "Commerce", "Arts", "Vocational"])
        strengths = st.multiselect(
            "Your strongest subjects",
            ["Math", "Physics", "Chemistry", "Biology", "Accounts", "Economics", "English", "Computer Science", "Design/Arts"],
        )
    with col2:
        goal = st.radio("Primary goal for next 3–4 years", ["Job", "Higher Studies", "Entrepreneurship", "Undecided"], index=1)
        exams = st.multiselect("Planning competitive exams?", ["JEE", "NEET", "CUET", "CAT", "GATE", "UPSC", "SSC", "Banking"], [])
    answers.update({"stream": stream, "strengths": strengths, "goal": goal, "exams": exams})

elif stage == "After Graduation":
    st.header("🎓 Graduate – After Degree/Diploma")
    col1, col2 = st.columns(2)
    with col1:
        degree = st.text_input("Your degree (e.g., B.Tech CSE, B.Com, B.Sc Physics)")
        skills = st.tags_input("Key skills (e.g., Python, Accounting, CAD, Marketing)") if hasattr(st, 'tags_input') else st.text_input("Key skills (comma separated)")
    with col2:
        post_goal = st.radio("Next step you prefer", ["Job", "Higher Studies (MS/MTech/MBA)", "Govt Exams", "Startup/Freelance", "Undecided"], index=0)
        projects = st.text_area("Notable projects/internships (optional)")
    answers.update({"degree": degree, "skills": skills, "goal": post_goal, "projects": projects})

else:
    st.header("💼 Working Professional")
    col1, col2 = st.columns(2)
    with col1:
        domain = st.selectbox("Current domain", ["IT/Software", "Embedded/Hardware", "Finance/Accounting", "Sales/Marketing", "Operations/Supply Chain", "Education/Training", "Other"])
        experience = st.slider("Years of experience", 0, 30, 3)
        current_role = st.text_input("Current role/title")
    with col2:
        switch_interest = st.radio("Open to switching domain?", ["Yes", "Maybe", "No"], index=1)
        upskill_time = st.radio("Time you can invest in upskilling", ["<5 hrs/week", "5–10 hrs/week", ">10 hrs/week"], index=1)
    answers.update({
        "domain": domain, "experience": experience, "current_role": current_role,
        "switch_interest": switch_interest, "upskill_time": upskill_time,
    })

# ----------------- KNOWLEDGE BASE -----------------
# A compact map of careers -> attributes (for rule-based filtering & skill roadmap).
CAREER_DB: Dict[str, Dict] = {
    # Tech / Engineering
    "Software Developer": {
        "tags": ["Tech", "Code", "Problem-Solving"],
        "skills": ["DSA", "Python/Java", "Git", "Databases", "System Design (basic)", "Web/Backend/Frontend"],
        "paths": ["B.Tech/Any + self-learning", "Bootcamps", "Open-source"],
        "suits": ["Working with Code", "Problem-Solving"],
    },
    "Embedded Systems Engineer": {
        "tags": ["Tech", "Hardware", "Firmware"],
        "skills": ["C/C++", "RTOS", "MCUs", "Schematics", "Protocols (I2C/SPI/CAN)", "Debugging"],
        "paths": ["ECE/EEE + projects", "IoT kits", "Internships"],
        "suits": ["Hands-on/Mechanical", "Working with Code"],
    },
    "Data Analyst": {
        "tags": ["Data", "Business"],
        "skills": ["SQL", "Excel", "Python (pandas)", "Data Viz", "Basic Stats"],
        "paths": ["Any degree + portfolio", "Google DA Cert"],
        "suits": ["Working with Data"],
    },
    "AI/ML Engineer": {
        "tags": ["AI", "Research", "Tech"],
        "skills": ["Python", "ML/DL", "NumPy/PyTorch", "MLOps (basic)", "Math"],
        "paths": ["CS/Math/ECE + projects", "Kaggle", "MS (optional)"],
        "suits": ["Research", "Working with Data", "Problem-Solving"],
    },
    "Cloud/DevOps Engineer": {
        "tags": ["Infra", "Automation"],
        "skills": ["Linux", "Docker", "CI/CD", "AWS/Azure/GCP", "Terraform"],
        "paths": ["Any IT + certs", "Hands-on labs"],
        "suits": ["Problem-Solving"],
    },

    # Business / Finance
    "Chartered Accountant / Auditor": {
        "tags": ["Finance", "Compliance"],
        "skills": ["Accounting", "Tax", "Audit", "Excel"],
        "paths": ["B.Com + CA", "Articleship"],
        "suits": ["Stability (Govt)", "High Salary"],
    },
    "Investment/Equity Analyst": {
        "tags": ["Finance", "Markets"],
        "skills": ["Financial Modeling", "Valuation", "Excel", "Python (optional)"],
        "paths": ["B.Com/BBA/Any + CFA (optional)"],
        "suits": ["Working with Data", "High Salary"],
    },
    "Business Analyst": {
        "tags": ["Biz", "Tech"],
        "skills": ["SQL", "Requirements", "Data Viz", "Stakeholder mgmt"],
        "paths": ["Any degree + portfolio"],
        "suits": ["Working with Data", "Working with People"],
    },

    # Creative / Design
    "UI/UX Designer": {
        "tags": ["Design", "Creativity"],
        "skills": ["Figma", "Wireframing", "User Research", "Prototyping"],
        "paths": ["Design degree (optional)", "Strong portfolio"],
        "suits": ["Creativity/Design", "Working with People"],
    },
    "Architect": {
        "tags": ["Design", "Math"],
        "skills": ["Architecture degree", "AutoCAD/Revit", "Modeling"],
        "paths": ["B.Arch + internship"],
        "suits": ["Creativity/Design", "Math"],
    },

    # Public sector / Exams
    "Civil Services / Govt Exams": {
        "tags": ["Govt", "Administration"],
        "skills": ["General Studies", "Aptitude", "Essay"],
        "paths": ["UPSC/State PSC/SSC/Banking"],
        "suits": ["Stability (Govt)"],
    },

    # Education / Research
    "Teacher/Trainer": {
        "tags": ["Education", "People"],
        "skills": ["Subject Expertise", "Communication", "Curriculum Design"],
        "paths": ["B.Ed/M.Ed/NET (for higher ed)"],
        "suits": ["Teaching/Training", "Work-Life Balance"],
    },
    "Research Scientist": {
        "tags": ["Research", "STEM"],
        "skills": ["Domain expertise", "Statistics", "Publishing"],
        "paths": ["MSc/PhD", "Research labs"],
        "suits": ["Research", "Impact/Meaning"],
    },

    # Entrepreneurship
    "Entrepreneur / Startup": {
        "tags": ["Business", "Risk"],
        "skills": ["Problem Discovery", "MVP", "Go-to-Market", "Finance basics"],
        "paths": ["Incubators", "Bootstrapping", "Family Business"],
        "suits": ["Freedom/Flexibility", "Startups/Business"],
    },
}

# ----------------- RULE ENGINE -----------------

def rule_filter(profile: Dict) -> List[str]:
    """Return a coarse list of relevant careers based on quick rules."""
    stage = profile.get("stage")
    interests = set(profile.get("interests", []))
    values = set(profile.get("values", []))
    family = set(profile.get("family_prof", []))
    location = profile.get("location_pref")

    candidates: List[str] = []

    # Interests → seed careers
    if {"Working with Code", "Problem-Solving"} & interests:
        candidates += ["Software Developer", "Cloud/DevOps Engineer", "AI/ML Engineer"]
    if {"Hands-on/Mechanical"} & interests:
        candidates += ["Embedded Systems Engineer"]
    if {"Working with Data"} & interests:
        candidates += ["Data Analyst", "Business Analyst", "Investment/Equity Analyst", "AI/ML Engineer"]
    if {"Creativity/Design"} & interests:
        candidates += ["UI/UX Designer", "Architect"]
    if {"Teaching/Training"} & interests:
        candidates += ["Teacher/Trainer"]
    if {"Research"} & interests:
        candidates += ["Research Scientist", "AI/ML Engineer"]
    if {"Startups/Business"} & interests or "Business" in family:
        candidates += ["Entrepreneur / Startup", "Business Analyst"]

    # Values → refine
    if "Stability (Govt)" in values:
        candidates += ["Civil Services / Govt Exams", "Teacher/Trainer"]
    if "High Salary" in values and "Finance/Accounting" in family:
        candidates += ["Investment/Equity Analyst", "Chartered Accountant / Auditor"]

    # Stage specifics
    if stage == "After Class 12":
        stream = profile.get("stream")
        strengths = set(profile.get("strengths", []))
        goal = profile.get("goal")
        if stream == "Science" and "Math" in strengths:
            candidates += ["Software Developer", "AI/ML Engineer", "Architect"]
        if stream == "Commerce":
            candidates += ["Business Analyst", "Chartered Accountant / Auditor", "Investment/Equity Analyst"]
        if stream == "Arts":
            candidates += ["UI/UX Designer", "Civil Services / Govt Exams", "Teacher/Trainer"]
        if goal == "Entrepreneurship":
            candidates += ["Entrepreneur / Startup"]

    elif stage == "After Graduation":
        degree = (profile.get("degree") or "").lower()
        if "cse" in degree or "it" in degree or "computer" in degree:
            candidates += ["Software Developer", "Data Analyst", "AI/ML Engineer", "Cloud/DevOps Engineer"]
        if "ece" in degree or "eee" in degree or "electronics" in degree:
            candidates += ["Embedded Systems Engineer", "AI/ML Engineer"]
        if "b.com" in degree or "commerce" in degree or "bba" in degree:
            candidates += ["Business Analyst", "Chartered Accountant / Auditor", "Investment/Equity Analyst"]
        if "b.arch" in degree or "architecture" in degree:
            candidates += ["Architect"]

    else:  # Working Professional
        domain = profile.get("domain")
        exp = int(profile.get("experience", 0))
        if domain in ["IT/Software"]:
            candidates += ["Software Developer", "Cloud/DevOps Engineer", "AI/ML Engineer", "Business Analyst"]
        if domain in ["Embedded/Hardware"]:
            candidates += ["Embedded Systems Engineer", "AI/ML Engineer"]
        if domain in ["Finance/Accounting"]:
            candidates += ["Chartered Accountant / Auditor", "Investment/Equity Analyst", "Business Analyst"]
        if exp >= 6:
            candidates += ["Entrepreneur / Startup"]

    # Location preference minor tweak (no strict filtering, just ordering could be added)
    # Dedup while preserving order
    seen = set()
    filtered = []
    for c in candidates:
        if c not in seen and c in CAREER_DB:
            filtered.append(c)
            seen.add(c)

    # Fallback if empty
    if not filtered:
        filtered = list(CAREER_DB.keys())[:6]
    return filtered

# ----------------- LOCAL AI (FLAN-T5) -----------------

@st.cache_resource(show_spinner=False)
def load_local_ai():
    if not _TRANSFORMERS_AVAILABLE:
        return None
    try:
        nlp = pipeline(
            "text2text-generation",
            model="google/flan-t5-small",
            device_map="auto",
        )
        return nlp
    except Exception:
        return None


def build_prompt(profile: Dict, candidates: List[str]) -> str:
    summary = json.dumps(profile, ensure_ascii=False, indent=2)
    cand = ", ".join(candidates)
    return (
        "You are a seasoned career counselor. Read the user's profile JSON and draft a personalized recommendation. "
        "Return a concise list of 5 career paths from the candidate set if possible, with for each: a one-line reason, top 4 skills to build, and first 3 actionable next steps. "
        "Consider interests, values, family context, and stage. Keep it specific and practical for India, but note if global opportunities align.\n\n"
        f"PROFILE:\n{summary}\n\n"
        f"CANDIDATE_CAREERS: {cand}\n\n"
        "OUTPUT FORMAT:\n"
        "- Career: <name>\n  Why: <reason>\n  Skills: <skill1>, <skill2>, <skill3>, <skill4>\n  Next: <step1>; <step2>; <step3>\n(repeat for 5 items)\n"
    )


def ai_generate(profile: Dict, candidates: List[str]) -> str:
    nlp = load_local_ai()
    if not nlp:
        return ""
    prompt = build_prompt(profile, candidates)
    try:
        out = nlp(prompt, max_new_tokens=320, temperature=0.3, do_sample=True)
        text = out[0]["generated_text"].strip()
        return text
    except Exception:
        return ""

# ----------------- ACTIONS -----------------

st.write("---")
colA, colB, colC = st.columns([1.2, 1, 1])
with colA:
    st.subheader("🧩 Build your recommendations")
    st.caption("We combine quick rules (for relevance) with a small local AI model (for personalization).")
with colB:
    show_raw = st.toggle("Show raw profile JSON", value=False)
with colC:
    run_ai = st.toggle("Use Free AI (FLAN-T5)", value=True if _TRANSFORMERS_AVAILABLE else False,
                      help="Turn off if you only want rule-based suggestions or if downloads are blocked.")

if st.button("🔍 Get Career Suggestions", use_container_width=True):
    with st.spinner("Analyzing your profile…"):
        # Normalize comma list for skills if text
        if isinstance(answers.get("skills"), str) and answers.get("skills"):
            answers["skills"] = [s.strip() for s in answers["skills"].split(",") if s.strip()]

        # 1) Rule-based shortlist
        shortlist = rule_filter(answers)

        # 2) AI enhancement (optional)
        ai_text = ai_generate(answers, shortlist) if run_ai else ""

    if show_raw:
        st.code(json.dumps(answers, indent=2), language="json")

    st.subheader("✨ Recommended Career Paths")

    # If AI produced structured lines, display them; else fall back to cards from DB
    if ai_text:
        st.markdown(ai_text)
    else:
        st.caption("(AI output unavailable – showing rule-based cards)")
        # Render cards
        rows = []
        for c in shortlist[:6]:
            meta = CAREER_DB.get(c, {})
            rows.append((c, meta))
        for i in range(0, len(rows), 3):
            cols = st.columns(3)
            for j, (name, meta) in enumerate(rows[i:i+3]):
                with cols[j]:
                    st.markdown(
                        f"<div class='card'><h3>{name}</h3>"
                        f"<div class='badge'>{', '.join(meta.get('tags', []))}</div>"
                        f"<p><small class='muted'>Why it may fit:</small></p>",
                        unsafe_allow_html=True,
                    )
                    suits = meta.get("suits", [])
                    st.write(" ".join([f"<span class='kpill'>{s}</span>" for s in suits]), unsafe_allow_html=True)
                    with st.expander("Skills to build"):
                        st.write(", ".join(meta.get("skills", [])))
                    with st.expander("First steps"):
                        for p in meta.get("paths", []):
                            st.write(f"• {p}")
                    st.write(" ")

    # Download profile & results
    export_payload = {
        "profile": answers,
        "rule_based_shortlist": rule_filter(answers),
        "ai_text": ai_text,
    }
    st.download_button(
        label="⬇️ Download Recommendation (JSON)",
        data=json.dumps(export_payload, indent=2),
        file_name="career_recommendation.json",
        mime="application/json",
    )

st.write("---")
st.markdown("<div class='footer'>Tip: The first AI run may download a small model (free). If you're offline or on a restricted network, turn off 'Use Free AI' to see rule-based cards.</div>", unsafe_allow_html=True)

# =============================
# How to run locally
# -----------------
# 1) Create a virtual environment (recommended)
#    python -m venv .venv
#    .venv\\Scripts\\activate   (Windows PowerShell)
#    source .venv/bin/activate   (macOS/Linux)
#
# 2) Install requirements
#    pip install -r requirements.txt
#
# 3) Start the app
#    streamlit run app.py
#    (If 'streamlit' not found) python -m streamlit run app.py
#
# =============================
# requirements.txt (create a new file with the lines below)
# --------------------------------------------------------
# streamlit>=1.33
# transformers>=4.43
# torch>=2.1; platform_system!='Darwin' or platform_machine!='arm64'
# torch>=2.1 ; sys_platform=='darwin' and platform_machine=='arm64' # install torch for Apple separately if needed
# accelerate>=0.30
# sentencepiece>=0.1.99
# protobuf<5
# --------------------------------------------------------
# Notes:
# - On Apple Silicon, you can install torch via: pip install torch --extra-index-url https://download.pytorch.org/whl/cpu
# - If model download is slow or blocked, toggle off "Use Free AI" and you'll still get rule-based cards.
