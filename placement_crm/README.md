# Student Placement & Recruitment Management System (Placement CRM)

A complete task-wise full-stack web application built with **Python (Flask)**, **MySQL**, and **HTML/CSS/Bootstrap** implementing all modules from your 1st to 4th meeting plans and Internship Project Report.

## Task-Wise Modules Implemented
- **Task 1 (Database & Constraints - `schema.sql`):** Relational MySQL schema with foreign keys, unique email/registration numbers, and duplicate application prevention (`UNIQUE(student_id, job_id)`).
- **Task 2 (Student Module):** Registration, Login, Profile Enhancement (personal, semester-wise CGPA, skills, experience, location, PDF resume upload with validation), Profile Completion %, Placement Phase Opt-In/Out, Job Filtering, Automated Eligibility Checker, Job Application, and Interview Tracking.
- **Task 3 (Admin & Analytics Dashboard):** Real-time placement statistics (Total/Approved/Pending Students, Placement Active, Companies, Job Openings, Applications, Selected, Placement %), Two-step Student & Placement Registration Approvals with remarks, Application Status Workflow (`Applied` -> `Under Review` -> `Shortlisted` -> `Selected` / `Rejected`), and CSV/Excel Export.
- **Task 4 (Company & Job Management):** Company CRUD (Company Code, HR details, Industry, Active/Inactive status) and Job Openings CRUD (Package, Min CGPA, Required Skills, Experience, Vacancies, Deadline).
- **Task 5 (Interview Management):** Schedule multi-round interviews (`Aptitude Test`, `Technical Interview`, `HR Interview`, `Final Selection`), set date/time & location/meeting link, and record attendance/feedback/results.

## Setup & Run Instructions
1. **Database Setup:** Import `schema.sql` into MySQL (`mysql -u root -p < schema.sql` or via phpMyAdmin).
2. **Configure DB Credentials:** Open `app.py` and update `DB_CONFIG` if your MySQL user/password differs.
3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Run Application:**
   ```bash
   python app.py
   ```
5. **Access Portal:** Open `http://127.0.0.1:5000` in your browser.
   - **Default Admin Login:** `admin@college.edu` / `admin123`
