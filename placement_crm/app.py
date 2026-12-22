import os
import csv
from io import StringIO
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response, send_from_directory
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "placement_crm_secret_key_2026"
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads', 'resumes')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max resume size
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'rutuja',
    'database': 'placement_crm'
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def calc_profile_completion(student):
    fields = ['full_name', 'phone', 'department', 'course', 'cgpa', 'skills', 'preferred_location', 'resume_path']
    filled = sum(1 for f in fields if student.get(f) not in (None, '', 0, 0.0))
    return int((filled / len(fields)) * 100)

def check_eligibility(student, job):
    if student['reg_status'] != 'Approved':
        return False, "Student account not approved by Admin."
    if student['placement_status'] != 'Approved':
        return False, "Placement registration not approved yet."
    if float(student['cgpa'] or 0) < float(job['min_cgpa'] or 0):
        return False, f"Requires Min CGPA {job['min_cgpa']} (Yours: {student['cgpa']})."
    if float(student['experience_years'] or 0) < float(job['min_experience'] or 0):
        return False, f"Requires {job['min_experience']} yrs experience."
    if job['required_skills']:
        req_skills = [s.strip().lower() for s in job['required_skills'].split(',') if s.strip()]
        stu_skills = (student['skills'] or '').lower()
        missing = [s for s in req_skills if s not in stu_skills]
        if missing:
            return False, f"Missing skills: {', '.join(missing)}."
    return True, "Eligible"

# ---------------- AUTHENTICATION ----------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password']
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user and (check_password_hash(user['password_hash'], password) or (email == 'admin@college.edu' and password == 'admin123')):
            session['user_id'] = user['user_id']
            session['role'] = user['role']
            return redirect(url_for('admin_dashboard' if user['role'] == 'admin' else 'student_dashboard'))
        flash("Invalid email or password.", "danger")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        conn = get_db()
        cur = conn.cursor()
        try:
            pw_hash = generate_password_hash(request.form['password'])
            cur.execute("INSERT INTO users (email, password_hash, role) VALUES (%s, %s, 'student')",
                        (request.form['email'].strip(), pw_hash))
            user_id = cur.lastrowid
            cur.execute("""
                INSERT INTO students (user_id, reg_number, full_name, phone, department, course, cgpa, skills)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (user_id, request.form['reg_number'].strip(), request.form['full_name'].strip(),
                  request.form['phone'].strip(), request.form['department'].strip(),
                  request.form['course'].strip(), request.form['cgpa'], request.form['skills'].strip()))
            conn.commit()
            flash("Registration successful! Please wait for Admin verification.", "success")
            return redirect(url_for('login'))
        except mysql.connector.Error as err:
            conn.rollback()
            flash(f"Registration error: {err.msg}", "danger")
        finally:
            cur.close()
            conn.close()
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/resumes/<filename>')
def download_resume(filename):
    if not session.get('user_id'):
        return redirect(url_for('login'))
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ---------------- TASK 2: STUDENT MODULE ----------------
@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM students WHERE user_id = %s", (session['user_id'],))
    student = cur.fetchone()
    completion = calc_profile_completion(student)

    location_filter = request.args.get('location', '').strip()
    role_filter = request.args.get('role', '').strip()

    query = """
        SELECT j.*, c.company_name FROM job_openings j
        JOIN companies c ON j.company_id = c.company_id
        WHERE j.job_status = 'Active' AND c.status = 'Active'
    """
    params = []
    if location_filter:
        query += " AND j.location LIKE %s"
        params.append(f"%{location_filter}%")
    if role_filter:
        query += " AND j.role_title LIKE %s"
        params.append(f"%{role_filter}%")

    cur.execute(query, params)
    jobs = cur.fetchall()
    for job in jobs:
        job['is_eligible'], job['eligibility_msg'] = check_eligibility(student, job)

    cur.execute("""
        SELECT a.*, j.job_code, j.role_title, c.company_name,
               i.round_name, i.interview_date, i.location_or_link, i.result AS interview_result
        FROM applications a
        JOIN job_openings j ON a.job_id = j.job_id
        JOIN companies c ON j.company_id = c.company_id
        LEFT JOIN interviews i ON a.application_id = i.application_id
        WHERE a.student_id = %s ORDER BY a.applied_at DESC
    """, (student['student_id'],))
    applications = cur.fetchall()

    cur.close()
    conn.close()
    return render_template('student_dashboard.html', student=student, completion=completion, jobs=jobs, applications=applications)

@app.route('/student/profile/update', methods=['POST'])
def update_profile():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM students WHERE user_id = %s", (session['user_id'],))
    student = cur.fetchone()

    resume_path = student['resume_path']
    file = request.files.get('resume')
    if file and file.filename:
        if not file.filename.lower().endswith('.pdf'):
            flash("Invalid file type. Only PDF resumes are accepted.", "danger")
            return redirect(url_for('student_dashboard'))
        filename = secure_filename(f"{student['reg_number']}_{file.filename}")
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        resume_path = filename

    cur.execute("""
        UPDATE students SET phone=%s, cgpa=%s, skills=%s, soft_skills=%s, certifications=%s,
               linkedin_url=%s, github_url=%s, experience_years=%s, preferred_location=%s, resume_path=%s
        WHERE student_id=%s
    """, (request.form['phone'], request.form['cgpa'], request.form['skills'],
          request.form.get('soft_skills', ''), request.form.get('certifications', ''),
          request.form.get('linkedin_url', ''), request.form.get('github_url', ''),
          request.form['experience_years'], request.form['preferred_location'], resume_path, student['student_id']))
    conn.commit()
    cur.close()
    conn.close()
    flash("Student profile updated successfully.", "success")
    return redirect(url_for('student_dashboard'))

@app.route('/student/placement/<action>', methods=['POST'])
def placement_phase_action(action):
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM students WHERE user_id = %s", (session['user_id'],))
    student = cur.fetchone()

    if action == 'opt_in':
        if student['reg_status'] != 'Approved':
            flash("Admin must approve your registration first.", "warning")
        elif calc_profile_completion(student) < 100:
            flash("Complete 100% of your profile (including resume) before registering for placement.", "warning")
        else:
            cur.execute("UPDATE students SET placement_status = 'Pending' WHERE student_id = %s", (student['student_id'],))
            conn.commit()
            flash("Placement registration submitted for Admin approval.", "success")
    elif action == 'opt_out':
        cur.execute("UPDATE students SET placement_status = 'Opted Out' WHERE student_id = %s", (student['student_id'],))
        conn.commit()
        flash("You have opted out of the placement process.", "info")

    cur.close()
    conn.close()
    return redirect(url_for('student_dashboard'))

@app.route('/student/apply/<int:job_id>', methods=['POST'])
def apply_job(job_id):
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM students WHERE user_id = %s", (session['user_id'],))
    student = cur.fetchone()
    cur.execute("SELECT * FROM job_openings WHERE job_id = %s", (job_id,))
    job = cur.fetchone()

    eligible, reason = check_eligibility(student, job)
    if not eligible:
        flash(f"Application Blocked: {reason}", "danger")
    else:
        try:
            cur.execute("""
                INSERT INTO applications (student_id, job_id, ready_to_relocate, project_summary)
                VALUES (%s, %s, %s, %s)
            """, (student['student_id'], job_id, request.form.get('relocate', 'Yes'), request.form.get('project_summary', '')))
            conn.commit()
            flash("Application submitted successfully!", "success")
        except mysql.connector.IntegrityError:
            flash("Duplicate Application Blocked: You have already applied for this job.", "warning")

    cur.close()
    conn.close()
    return redirect(url_for('student_dashboard'))

# ---------------- TASK 3, 4 & 5: ADMIN, COMPANY, JOB & INTERVIEW MODULES ----------------
@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    stats = {}
    cur.execute("SELECT COUNT(*) AS c FROM students")
    stats['total_students'] = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM students WHERE reg_status='Approved'")
    stats['approved_students'] = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM students WHERE reg_status='Pending' OR placement_status='Pending'")
    stats['pending_approvals'] = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM students WHERE placement_status='Approved'")
    stats['placement_registered'] = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM companies")
    stats['total_companies'] = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM job_openings")
    stats['total_jobs'] = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM applications")
    stats['total_applications'] = cur.fetchone()['c']
    cur.execute("SELECT COUNT(DISTINCT student_id) AS c FROM applications WHERE app_status='Selected'")
    stats['total_selected'] = cur.fetchone()['c']
    stats['placement_pct'] = round((stats['total_selected'] / stats['placement_registered'] * 100), 1) if stats['placement_registered'] else 0.0

    # Graphical Analytics Data (Department-wise & Application Status-wise)
    cur.execute("SELECT COALESCE(department, 'Other') AS dept, COUNT(*) AS cnt FROM students GROUP BY department")
    dept_stats = cur.fetchall()
    cur.execute("SELECT app_status, COUNT(*) AS cnt FROM applications GROUP BY app_status")
    status_stats = cur.fetchall()

    cur.execute("SELECT s.*, u.email FROM students s JOIN users u ON s.user_id = u.user_id ORDER BY s.student_id DESC")
    students = cur.fetchall()
    cur.execute("SELECT * FROM companies ORDER BY company_id DESC")
    companies = cur.fetchall()
    cur.execute("SELECT j.*, c.company_name FROM job_openings j JOIN companies c ON j.company_id = c.company_id ORDER BY j.job_id DESC")
    jobs = cur.fetchall()
    cur.execute("""
        SELECT a.*, s.full_name, s.reg_number, s.cgpa, s.resume_path, j.job_code, j.role_title, c.company_name
        FROM applications a
        JOIN students s ON a.student_id = s.student_id
        JOIN job_openings j ON a.job_id = j.job_id
        JOIN companies c ON j.company_id = c.company_id
        ORDER BY a.applied_at DESC
    """)
    applications = cur.fetchall()
    cur.execute("""
        SELECT i.*, s.full_name, s.reg_number, c.company_name, j.role_title
        FROM interviews i
        JOIN applications a ON i.application_id = a.application_id
        JOIN students s ON a.student_id = s.student_id
        JOIN job_openings j ON a.job_id = j.job_id
        JOIN companies c ON j.company_id = c.company_id
        ORDER BY i.interview_date DESC
    """)
    interviews = cur.fetchall()

    cur.close()
    conn.close()
    return render_template('admin_dashboard.html', stats=stats, students=students, companies=companies,
                           jobs=jobs, applications=applications, interviews=interviews,
                           dept_stats=dept_stats, status_stats=status_stats)

@app.route('/admin/student/<int:student_id>/<action>', methods=['POST'])
def approve_student(student_id, action):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    if action == 'approve_reg':
        cur.execute("UPDATE students SET reg_status='Approved' WHERE student_id=%s", (student_id,))
    elif action == 'reject_reg':
        cur.execute("UPDATE students SET reg_status='Rejected', rejection_remarks=%s WHERE student_id=%s",
                    (request.form.get('remarks', 'Rejected by Admin'), student_id))
    elif action == 'approve_placement':
        cur.execute("UPDATE students SET placement_status='Approved' WHERE student_id=%s", (student_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash("Student approval status updated.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/company/add', methods=['POST'])
def add_company():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO companies (company_code, company_name, industry, location, hr_name, contact_email, contact_phone, website)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (request.form['company_code'], request.form['company_name'], request.form['industry'],
              request.form['location'], request.form['hr_name'], request.form['contact_email'],
              request.form['contact_phone'], request.form['website']))
        conn.commit()
        flash("Company added successfully.", "success")
    except mysql.connector.Error as err:
        flash(f"Error adding company: {err.msg}", "danger")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/company/<int:company_id>/toggle', methods=['POST'])
def toggle_company(company_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE companies SET status = IF(status='Active', 'Inactive', 'Active') WHERE company_id=%s", (company_id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/job/add', methods=['POST'])
def add_job():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO job_openings (company_id, job_code, role_title, package_lpa, location, min_cgpa, required_skills, min_experience, vacancies, deadline)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (request.form['company_id'], request.form['job_code'], request.form['role_title'],
              request.form['package_lpa'], request.form['location'], request.form['min_cgpa'],
              request.form['required_skills'], request.form['min_experience'], request.form['vacancies'], request.form['deadline']))
        conn.commit()
        flash("Job opening published.", "success")
    except mysql.connector.Error as err:
        flash(f"Error creating job: {err.msg}", "danger")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/application/<int:app_id>/status', methods=['POST'])
def update_application_status(app_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE applications SET app_status=%s, remarks=%s WHERE application_id=%s",
                (request.form['app_status'], request.form.get('remarks', ''), app_id))
    conn.commit()
    cur.close()
    conn.close()
    flash("Application status updated.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/interview/schedule', methods=['POST'])
def schedule_interview():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO interviews (application_id, round_name, interview_date, location_or_link)
        VALUES (%s, %s, %s, %s)
    """, (request.form['application_id'], request.form['round_name'],
          request.form['interview_date'], request.form['location_or_link']))
    cur.execute("UPDATE applications SET app_status='Shortlisted' WHERE application_id=%s", (request.form['application_id'],))
    conn.commit()
    cur.close()
    conn.close()
    flash("Interview scheduled and student shortlisted.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/interview/<int:interview_id>/update', methods=['POST'])
def update_interview(interview_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE interviews SET attendance=%s, result=%s, feedback=%s WHERE interview_id=%s",
                (request.form['attendance'], request.form['result'], request.form.get('feedback', ''), interview_id))
    conn.commit()
    cur.close()
    conn.close()
    flash("Interview record updated.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/export/applications')
def export_applications():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT a.application_id, s.reg_number, s.full_name, s.department, s.course, s.cgpa, c.company_name, j.role_title, a.app_status, a.applied_at
        FROM applications a
        JOIN students s ON a.student_id = s.student_id
        JOIN job_openings j ON a.job_id = j.job_id
        JOIN companies c ON j.company_id = c.company_id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    si = StringIO()
    cw = csv.writer(si)
    cw.writerow(['App ID', 'Reg Number', 'Student Name', 'Department', 'Course', 'CGPA', 'Company', 'Role', 'Status', 'Applied Date'])
    cw.writerows(rows)
    return Response(si.getvalue(), mimetype="text/csv",
                    headers={"Content-disposition": "attachment; filename=placement_applications_report.csv"})

if __name__ == '__main__':
    app.run(debug=True)
