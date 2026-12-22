CREATE DATABASE IF NOT EXISTS placement_crm;
USE placement_crm;

-- Task 1: Users & Role-Based Authentication
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('student', 'admin') NOT NULL DEFAULT 'student',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Task 2: Student Module & Two-Step Approval Workflow
CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    reg_number VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    department VARCHAR(80),
    course VARCHAR(80),
    cgpa DECIMAL(4,2) DEFAULT 0.00,
    skills TEXT,
    soft_skills TEXT,
    certifications TEXT,
    linkedin_url VARCHAR(200),
    github_url VARCHAR(200),
    experience_years DECIMAL(3,1) DEFAULT 0.0,
    preferred_location VARCHAR(100),
    resume_path VARCHAR(255),
    reg_status ENUM('Pending', 'Approved', 'Rejected') DEFAULT 'Pending',
    placement_status ENUM('Not Registered', 'Pending', 'Approved', 'Rejected', 'Opted Out') DEFAULT 'Not Registered',
    rejection_remarks TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Task 4A: Company Management Module
CREATE TABLE IF NOT EXISTS companies (
    company_id INT AUTO_INCREMENT PRIMARY KEY,
    company_code VARCHAR(30) NOT NULL UNIQUE,
    company_name VARCHAR(120) NOT NULL,
    industry VARCHAR(80),
    location VARCHAR(100),
    hr_name VARCHAR(100),
    contact_email VARCHAR(120),
    contact_phone VARCHAR(20),
    website VARCHAR(150),
    status ENUM('Active', 'Inactive') DEFAULT 'Active'
);

-- Task 4B: Job Opening Module
CREATE TABLE IF NOT EXISTS job_openings (
    job_id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    job_code VARCHAR(30) NOT NULL UNIQUE,
    role_title VARCHAR(120) NOT NULL,
    package_lpa DECIMAL(5,2) NOT NULL,
    location VARCHAR(100) NOT NULL,
    min_cgpa DECIMAL(4,2) DEFAULT 0.00,
    required_skills TEXT,
    min_experience DECIMAL(3,1) DEFAULT 0.0,
    vacancies INT DEFAULT 1,
    deadline DATE,
    job_status ENUM('Active', 'Closed') DEFAULT 'Active',
    FOREIGN KEY (company_id) REFERENCES companies(company_id) ON DELETE CASCADE
);

-- Task 2 & 3: Job Applications with Duplicate Prevention
CREATE TABLE IF NOT EXISTS applications (
    application_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    job_id INT NOT NULL,
    ready_to_relocate ENUM('Yes', 'No') DEFAULT 'Yes',
    project_summary TEXT,
    app_status ENUM('Applied', 'Under Review', 'Shortlisted', 'Selected', 'Rejected') DEFAULT 'Applied',
    remarks TEXT,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_student_job (student_id, job_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES job_openings(job_id) ON DELETE CASCADE
);

-- Task 5: Interview Management Module
CREATE TABLE IF NOT EXISTS interviews (
    interview_id INT AUTO_INCREMENT PRIMARY KEY,
    application_id INT NOT NULL,
    round_name ENUM('Aptitude Test', 'Technical Interview', 'HR Interview', 'Final Selection') NOT NULL,
    interview_date DATETIME NOT NULL,
    location_or_link VARCHAR(255) NOT NULL,
    attendance ENUM('Scheduled', 'Attended', 'Absent') DEFAULT 'Scheduled',
    feedback TEXT,
    result ENUM('Pending', 'Pass', 'Fail') DEFAULT 'Pending',
    FOREIGN KEY (application_id) REFERENCES applications(application_id) ON DELETE CASCADE
);

-- Seed Default Admin (admin@college.edu / admin123)
INSERT IGNORE INTO users (email, password_hash, role)
VALUES ('admin@college.edu', 'default_admin_placeholder', 'admin');
