# 🎓 Arivu Nest LMS — Admin Management Portal (Module 1)

> A full-stack Learning Management System (LMS) admin portal built with **Python, Flask, and MySQL** for structuring multi-duration courses, delivering multimedia study materials, and authoring audio-assisted MCQ assessments.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.3-000000?style=for-the-badge&logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-Relational%20DB-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5%20%2F%20CSS3-Responsive%20UI-E34F26?style=for-the-badge&logo=html5&logoColor=white)

---

## 📌 Project Overview

**Arivu Nest LMS (Module 1: Admin Portal)** is the administrative backbone of the Arivu Nest learning platform. It enables educators and administrators to organize courses across flexible learning tracks, manage day-by-day curricula, distribute large PDF and video learning resources, and build interactive multiple-choice assessments with optional audio prompts.

Designed with clean relational data modeling, server-side validation, and responsive server-rendered templates, this module demonstrates end-to-end backend engineering, file-handling security, and CRUD lifecycle management.

---

## ✨ Key Features

### 1. Hierarchical Course & Curriculum Builder
- **Multi-Track Course Creation:** Automatically provisions every new course across **6 durations** (`Daily`, `Weekly`, `7 Days`, `1 Month`, `3 Months`, `4 Months`) and **2 delivery modes** (`Online`, `Offline`) with case-insensitive duplicate prevention.
- **Day-Wise Module Scheduling:** Map modules to specific course tracks and day numbers (`Day 1` up to `Day 120` depending on duration) with strict boundary validation.
- **Interactive Curriculum Explorer:** Expandable nested accordion tree on the Admin Dashboard (`Course → Duration → Format → Day → Modules`).

### 2. Multimedia Study Material Management
- **PDF Notes & Video Lectures:** Attach PDF documents and video lessons (`.mp4`, `.mov`, `.webm`) directly to individual course modules (supports uploads up to **250 MB**).
- **In-Browser Viewing & Streaming:** Inline PDF rendering and conditional HTTP video streaming (`conditional=True` for seekable playback), alongside dedicated attachment download endpoints.
- **Centralized Materials Library:** Unified chronological feed combining module PDFs and videos with course, duration, format, and day metadata.

### 3. Audio-Assisted MCQ Assignment Engine
- **Dynamic Assessment Builder:** JavaScript-powered form builder to add unlimited MCQ questions (4 options + designated correct answer) per assignment.
- **Per-Question Audio Support:** Upload optional audio clips (`.mp3`, `.wav`, `.ogg`, `.m4a`) per question for listening comprehension or verbal prompts, rendered with native HTML5 audio players.
- **Supplementary Assignment PDFs:** Attach reference or worksheet PDFs to any assignment.
- **Full CRUD Lifecycle:** View question breakdowns, edit assignment metadata, and delete assignments with **automatic cascading cleanup** of both database records and physical audio/PDF files on disk.

### 4. Student Onboarding & Live KPI Dashboard
- **Admin Overview Metrics:** Real-time counts for total active courses and registered students.
- **Student Registration:** Streamlined enrollment form capturing student name, email, and phone number.

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3, Flask 3.1.3, Werkzeug 3.1.9 |
| **Templating & Frontend** | Jinja2 3.1.6, HTML5, CSS3 (Responsive Grid/Flexbox), Vanilla JavaScript |
| **Database** | MySQL (`mysql-connector-python`) |
| **File Storage** | Local structured filesystem (`static/uploads/{modules,videos,audio,assignments}`) |

---

## 🗄️ Database Architecture

The application connects to the `arivu_nest_lms` MySQL database. Core module, resource, and assignment tables are **auto-initialized** at runtime with foreign-key cascading deletes (`ON DELETE CASCADE`):

- `courses` — Course catalog across durations and learning formats *(prerequisite table)*
- `students` — Registered student records *(prerequisite table)*
- `course_modules` — Day-wise curriculum modules tied to course, duration, and format
- `module_resources` — Uploaded module PDF metadata (`original_file_name`, `stored_file_name`)
- `video_resources` — Uploaded module video metadata
- `assignments` — Assignment headers mapped to course, duration, format, and day
- `assignment_questions` — Question text and optional audio file references
- `question_options` — 4 MCQ options per question with `is_correct` flag
- `assignment_resources` — Supplementary PDF attachments for assignments

---

## 🔒 Engineering & Security Practices

- **SQL Injection Prevention:** All database queries use parameterized `%s` placeholders via `mysql.connector`.
- **Safe File Handling:** Uploaded filenames are sanitized with `werkzeug.utils.secure_filename` and prefixed with `uuid.uuid4()` to prevent filename collisions and directory traversal.
- **Upload Guardrails:** Strict server-side extension allowlists for PDFs, videos, and audio files, plus a `250 MB` request cap with a custom `413` error handler.
- **Resource & Transaction Hygiene:** Explicit `commit()` / `rollback()` error handling, `finally` blocks to guarantee cursor/connection closure, and synchronized disk file cleanup when records are deleted.

---

## 🔌 Application Routes Overview

| Route | Methods | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Admin Dashboard with KPI overview & nested course explorer |
| `/create-course` | `GET`, `POST` | Create a new course across all durations and formats |
| `/add-student` | `GET`, `POST` | Register a new student |
| `/manage-modules` | `GET`, `POST` | Create day-wise modules for a course track |
| `/upload-module-pdf` | `GET`, `POST` | Upload PDF study notes for a module |
| `/upload-module-video` | `GET`, `POST` | Upload video lectures for a module |
| `/study-materials` | `GET` | Browse, preview, stream, and download all study materials |
| `/create-assignment` | `GET`, `POST` | Build multi-question MCQ assignments with optional audio |
| `/upload-assignment-pdf` | `GET`, `POST` | Attach supplementary PDFs to an assignment |
| `/assignments` | `GET` | Manage assignments, question counts, and attached PDFs |
| `/assignment/<id>` | `GET` | View assignment details, audio-enabled MCQs, and PDFs |
| `/edit-assignment/<id>` | `GET`, `POST` | Update assignment metadata |
| `/delete-assignment/<id>` | `POST` | Delete assignment and clean up associated disk files |

---

## 📁 Project Structure

```text
arivu-nest-lms-prototype-module1-admin/
├── README.md
├── requirements.txt
└── module1_admin/
    ├── app.py                          # Flask application, routes, DB schema & file handlers
    ├── templates/
    │   ├── dashboard.html              # Main Admin Dashboard & course hierarchy explorer
    │   ├── create_course.html          # Course creation interface
    │   ├── manage_modules.html         # Day-wise module creation form
    │   ├── view_study_materials.html   # Unified PDF & video study material library
    │   └── add_student.html            # Student registration form
    └── static/                         # Auto-created at runtime for uploaded media
        └── uploads/
            ├── modules/                # Module PDF files
            ├── videos/                 # Module video files
            ├── audio/                  # Question audio clips
            └── assignments/            # Assignment PDF files
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- MySQL Server

### 1. Clone / Extract the Project
```bash
git clone <your-repository-url>
cd arivu-nest-lms-prototype-module1-admin
```

### 2. Create & Activate a Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
pip install mysql-connector-python
```

### 4. Configure the MySQL Database
Create the `arivu_nest_lms` database and the two base tables (`courses` and `students`)—all remaining module, resource, and assignment tables are created automatically by the app on startup:

```sql
CREATE DATABASE IF NOT EXISTS arivu_nest_lms;
USE arivu_nest_lms;

CREATE TABLE IF NOT EXISTS courses (
    course_id INT AUTO_INCREMENT PRIMARY KEY,
    course_name VARCHAR(100) NOT NULL,
    description TEXT,
    duration VARCHAR(50) NOT NULL,
    course_format VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    student_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone VARCHAR(30) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Update `get_db_connection()` in `module1_admin/app.py` with your local MySQL credentials if needed (or load them via environment variables before deploying).

### 5. Run the Application
```bash
python module1_admin/app.py
```
Open your browser and navigate to **`http://127.0.0.1:5000`**.

---

## 🗺️ Roadmap & Planned Enhancements

- **Authentication & Role-Based Access Control (RBAC):** Admin login sessions and separate Student/Instructor portals.
- **Environment Configuration:** Move database credentials to `.env` / environment variables (`python-dotenv`).
- **Live Activity Audit Log:** Populate the dashboard's *Recent Activities* feed with real-time admin actions.
- **Cloud Object Storage:** Optional S3/GCS adapter for production media hosting.

---
module 1 demo video link  - https://drive.google.com/file/d/16fXrTFVqAoyghbj-i74OM3Bgm8OiHZVJ/view?usp=sharing

<p align="center">
  Built with ❤️ for <strong>Arivu Nest LMS</strong>
</p>
