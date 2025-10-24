import streamlit as st
import json
import os
import hashlib
from fpdf import FPDF
from datetime import datetime

USERS_FILE = "users.json"
SAVED_DIR = "saved_resumes"

# --- Utilities ---
def ensure_storage():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w") as f:
            json.dump({}, f)
    if not os.path.exists(SAVED_DIR):
        os.makedirs(SAVED_DIR)

def load_users():
    with open(USERS_FILE, "r") as f:
        try:
            return json.load(f)
        except:
            return {}

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def authenticate(username, password):
    users = load_users()
    if username in users and users[username]["pw"] == hash_password(password):
        return True
    return False

def register_user(username, password):
    users = load_users()
    if username in users:
        return False, "Username already exists"
    users[username] = {
        "pw": hash_password(password),
        "created": str(datetime.utcnow())
    }
    save_users(users)
    return True, "Registered"

# --- PDF generation ---
class ResumePDF(FPDF):
    def header(self):
        pass

def generate_pdf(resume_data, username, template="Classic"):
    pdf = ResumePDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Fonts
    font_regular = os.path.join(os.path.dirname(__file__), "DejaVuSans.ttf")
    font_bold    = os.path.join(os.path.dirname(__file__), "DejaVuSans-Bold.ttf")
    pdf.add_font('DejaVu', '', font_regular, uni=True)
    pdf.add_font('DejaVu', 'B', font_bold, uni=True)

    # Horizontal line helper
    def hr(y_offset=4):
        pdf.set_line_width(0.5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(y_offset)

    # --- Templates ---
    if template == "Classic":
        heading_font = ("DejaVu", "B", 14)
        body_font = ("DejaVu", "", 11)
        section_spacing = 2
    elif template == "Modern":
        heading_font = ("DejaVu", "B", 16)
        body_font = ("DejaVu", "", 12)
        section_spacing = 4
    elif template == "Minimal":
        heading_font = ("DejaVu", "B", 12)
        body_font = ("DejaVu", "", 10)
        section_spacing = 1
    else:
        heading_font = ("DejaVu", "B", 14)
        body_font = ("DejaVu", "", 11)
        section_spacing = 2

    # --- Name and Contact ---
    pdf.set_font(*heading_font)
    pdf.cell(0, 10, resume_data.get("name", "Unnamed"), ln=True)

    pdf.set_font(*body_font)
    contact = f'{resume_data.get("email","")} | {resume_data.get("phone","")}'
    pdf.cell(0, 8, contact, ln=True)
    pdf.ln(6)

    # --- Professional Summary ---
    if resume_data.get("summary"):
        pdf.set_font(*heading_font)
        pdf.cell(0, 8, "Professional Summary", ln=True)
        hr()
        pdf.set_font(*body_font)
        pdf.multi_cell(0, 6, resume_data["summary"])
        pdf.ln(section_spacing)

    # --- Education ---
    ed = resume_data.get("education", [])
    if ed:
        pdf.set_font(*heading_font)
        pdf.cell(0, 8, "Education", ln=True)
        hr()
        pdf.set_font(*body_font)
        for e in ed:
            pdf.cell(0, 6, f'{e.get("degree","")} — {e.get("institution","")} ({e.get("year","")})', ln=True)
            if e.get("details"):
                pdf.multi_cell(0, 6, e["details"])
        pdf.ln(section_spacing)

    # --- Experience ---
    ex = resume_data.get("experience", [])
    if ex:
        pdf.set_font(*heading_font)
        pdf.cell(0, 8, "Experience", ln=True)
        hr()
        pdf.set_font(*body_font)
        for e in ex:
            pdf.cell(0, 6, f'{e.get("role","")} — {e.get("company","")} ({e.get("period","")})', ln=True)
            if e.get("details"):
                pdf.multi_cell(0, 6, e["details"])
        pdf.ln(section_spacing)

    # --- Projects ---
    pr = resume_data.get("projects", [])
    if pr:
        pdf.set_font(*heading_font)
        pdf.cell(0, 8, "Projects", ln=True)
        hr()
        pdf.set_font(*body_font)
        for p in pr:
            pdf.cell(0, 6, f'{p.get("title","")}:', ln=True)
            if p.get("description"):
                pdf.multi_cell(0, 6, p["description"])
        pdf.ln(section_spacing)

    # --- Skills ---
    skills = resume_data.get("skills", [])
    if skills:
        pdf.set_font(*heading_font)
        pdf.cell(0, 8, "Skills", ln=True)
        hr()
        pdf.set_font(*body_font)
        pdf.multi_cell(0, 6, ", ".join(skills))
        pdf.ln(section_spacing)

    # --- Save PDF ---
    filename = f"{username}_{resume_data.get('name','resume')}_{int(datetime.utcnow().timestamp())}.pdf"
    path = os.path.join(SAVED_DIR, filename)
    pdf.output(path)
    return path

# --- App ---
def main():
    st.set_page_config(page_title="Resume Builder", layout="wide")
    ensure_storage()
    st.title("📄 Resume Builder — with Login & Templates")

    # Session state
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "username" not in st.session_state:
        st.session_state.username = ""
    if "resume" not in st.session_state:
        st.session_state.resume = {}
    if "template" not in st.session_state:
        st.session_state.template = "Classic"

    # --- Sidebar ---
    st.sidebar.header("Account")
    if not st.session_state.logged_in:
        tab = st.sidebar.radio("Action", ["Login", "Sign up", "Guest"])
        if tab == "Login":
            user = st.sidebar.text_input("Username")
            pw = st.sidebar.text_input("Password", type="password")
            if st.sidebar.button("Login"):
                if authenticate(user, pw):
                    st.session_state.logged_in = True
                    st.session_state.username = user
                    st.sidebar.success(f"Logged in as {user}")
                else:
                    st.sidebar.error("Invalid username or password")
        elif tab == "Sign up":
            user = st.sidebar.text_input("Choose username", key="signup_user")
            pw = st.sidebar.text_input("Choose password", type="password", key="signup_pw")
            if st.sidebar.button("Create account"):
                ok, msg = register_user(user, pw)
                if ok:
                    st.sidebar.success("Account created — you can now login")
                else:
                    st.sidebar.error(msg)
        else:
            if st.sidebar.button("Continue as Guest"):
                st.session_state.logged_in = True
                st.session_state.username = "guest"
                st.sidebar.info("Using temporary guest session")
    else:
        st.sidebar.write(f"Signed in: **{st.session_state.username}**")
        if st.sidebar.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.resume = {}
            st.experimental_rerun()

    st.markdown("---")

    # --- Main Form ---
    if st.session_state.logged_in:
        st.header("Build your resume")
        col1, col2 = st.columns([2, 1])
        with col1:
            # Personal Info
            st.subheader("Personal")
            name = st.text_input("Full name", value=st.session_state.resume.get("name",""))
            email = st.text_input("Email", value=st.session_state.resume.get("email",""))
            phone = st.text_input("Phone", value=st.session_state.resume.get("phone",""))
            summary = st.text_area("Professional summary", value=st.session_state.resume.get("summary",""), height=120)

            # Template selection
            st.subheader("Choose Resume Template")
            template = st.radio("Template Style", ["Classic", "Modern", "Minimal"], index=0)
            st.session_state.template = template

            # Education
            st.subheader("Education")
            education = st.session_state.resume.get("education", [])
            if "edu_count" not in st.session_state:
                st.session_state.edu_count = max(1, len(education))
            edu_count = st.number_input("Number of education entries", min_value=1, max_value=10, value=st.session_state.edu_count, step=1)
            st.session_state.edu_count = edu_count
            new_education = []
            for i in range(int(edu_count)):
                st.markdown(f"**Education #{i+1}**")
                deg = st.text_input(f"Degree #{i+1}", value=(education[i]["degree"] if i < len(education) else ""))
                inst = st.text_input(f"Institution #{i+1}", value=(education[i]["institution"] if i < len(education) else ""))
                year = st.text_input(f"Year/Duration #{i+1}", value=(education[i]["year"] if i < len(education) else ""))
                details = st.text_area(f"Details #{i+1}", value=(education[i]["details"] if i < len(education) else ""), height=100)
                new_education.append({"degree":deg, "institution":inst, "year":year, "details":details})
            education = new_education

            # Experience
            st.subheader("Experience")
            experience = st.session_state.resume.get("experience", [])
            if "exp_count" not in st.session_state:
                st.session_state.exp_count = max(1, len(experience))
            exp_count = st.number_input("Number of experience entries", min_value=0, max_value=10, value=st.session_state.exp_count, step=1)
            st.session_state.exp_count = exp_count
            new_experience = []
            for i in range(int(exp_count)):
                st.markdown(f"**Experience #{i+1}**")
                role = st.text_input(f"Role #{i+1}", value=(experience[i]["role"] if i < len(experience) else ""))
                comp = st.text_input(f"Company #{i+1}", value=(experience[i]["company"] if i < len(experience) else ""))
                period = st.text_input(f"Period #{i+1}", value=(experience[i]["period"] if i < len(experience) else ""))
                details = st.text_area(f"Details #{i+1}", value=(experience[i]["details"] if i < len(experience) else ""), height=120)
                new_experience.append({"role":role, "company":comp, "period":period, "details":details})
            experience = new_experience

            # Projects
            st.subheader("Projects")
            projects = st.session_state.resume.get("projects", [])
            if "proj_count" not in st.session_state:
                st.session_state.proj_count = max(1, len(projects))
            proj_count = st.number_input("Number of projects", min_value=0, max_value=10, value=st.session_state.proj_count, step=1)
            st.session_state.proj_count = proj_count
            new_projects = []
            for i in range(int(proj_count)):
                title = st.text_input(f"Project title #{i+1}", value=(projects[i]["title"] if i < len(projects) else ""))
                desc = st.text_area(f"Project description #{i+1}", value=(projects[i]["description"] if i < len(projects) else ""), height=120)
                new_projects.append({"title":title, "description":desc})
            projects = new_projects

            # Skills
            st.subheader("Skills")
            skills_text = st.text_input("Enter skills separated by commas", value=", ".join(st.session_state.resume.get("skills", [])))
            skills = [s.strip() for s in skills_text.split(",") if s.strip()]

            # Save resume to session
            st.session_state.resume = {
                "name": name,
                "email": email,
                "phone": phone,
                "summary": summary,
                "education": education,
                "experience": experience,
                "projects": projects,
                "skills": skills
            }

            # --- Buttons ---
            if st.button("Save resume (server)"):
                user = st.session_state.username or "guest"
                fname = f"{user}_{name.replace(' ','_')}_{int(datetime.utcnow().timestamp())}.json"
                path = os.path.join(SAVED_DIR, fname)
                with open(path, "w") as f:
                    json.dump(st.session_state.resume, f, indent=2)
                st.success(f"Saved resume JSON to {path}")

            if st.button("Export as PDF"):
                pdf_path = generate_pdf(
                    st.session_state.resume,
                    st.session_state.username,
                    template=st.session_state.template
                )
                with open(pdf_path, "rb") as f:
                    st.download_button(label="Download PDF", data=f, file_name=os.path.basename(pdf_path), mime="application/pdf")
                st.success("PDF generated — click download button above")

        # --- Preview ---
        with col2:
            st.subheader("Preview")
            r = st.session_state.resume
            st.markdown(f"### {r.get('name','')}")
            st.write(f"**Email:** {r.get('email','')}  \n**Phone:** {r.get('phone','')}")
            if r.get("summary"):
                st.markdown("**Summary**")
                st.write(r["summary"])
            if r.get("education"):
                st.markdown("**Education**")
                for e in r["education"]:
                    st.write(f"- **{e.get('degree','')}**, {e.get('institution','')} ({e.get('year','')})")
                    if e.get("details"):
                        st.write(f"  - {e['details']}")
            if r.get("experience"):
                st.markdown("**Experience**")
                for e in r["experience"]:
                    st.write(f"- **{e.get('role','')}**, {e.get('company','')} ({e.get('period','')})")
                    if e.get("details"):
                        st.write(f"  - {e['details']}")
            if r.get("projects"):
                st.markdown("**Projects**")
                for p in r["projects"]:
                    st.write(f"- **{p.get('title','')}** — {p.get('description','')}")
            if r.get("skills"):
                st.markdown("**Skills**")
                st.write(", ".join(r["skills"]))

            st.markdown("---")
            st.subheader("Saved Resumes")
            user_files = [fn for fn in os.listdir(SAVED_DIR) if fn.startswith(st.session_state.username + "_")]
            if user_files:
                for fn in sorted(user_files, reverse=True):
                    st.write(fn)
                    if st.button(f"Download {fn}", key=f"dl_{fn}"):
                        with open(os.path.join(SAVED_DIR, fn), "rb") as f:
                            st.download_button(label=f"Download {fn}", data=f, file_name=fn)
            else:
                st.write("No saved resumes yet for this user.")
            st.caption("Files are stored locally. For production, connect to external storage.")

    else:
        st.info("Please login, sign up, or continue as guest from the sidebar to use the resume builder.")

if __name__ == "__main__":
    main()
