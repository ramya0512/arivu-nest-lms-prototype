# 🎓 Arivu Nest LMS – Learning Management System

## 📌 Project Overview

**Arivu Nest LMS** is a web-based Learning Management System developed using Python Flask and MySQL.

The main objective of this project is to provide an online platform where students can access courses, learn daily lessons, submit assignments, attend final examinations, view their results, and receive certificates after successfully completing a course.

The system also provides administrative features to manage courses, learning modules, assignments, and student activities.

## 🎯 Project Objectives

- Provide an organized online learning platform.
- Manage courses and daily learning modules.
- Track student learning progress.
- Allow students to submit assignments online.
- Conduct final examinations with automatic grading.
- Generate PDF certificates for students who pass their examinations.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| MySQL | Database management |
| HTML | Web page structure |
| CSS | Web page styling |
| JavaScript | Frontend interactions |
| Flask-Login | Login management support |
| Werkzeug | Password hashing |
| ReportLab | PDF certificate generation |
| Git & GitHub | Version control |

## ✨ Main Modules

### 1. Admin Course Builder Module

- Course management
- Course details management
- Learning module creation
- Daily lesson organization

### 2. Student & Certificate Module

**Student Authentication**
- Student registration
- Student login and logout
- Secure password hashing

**Daily Learning**
- View available courses
- Access daily lessons
- Sequential module unlocking
- Track completed modules

**Assignment Management**
- View course assignments
- Upload assignment files
- Submit assignments
- Admin marks and feedback

**Final Examination**
- Create final examinations
- Add multiple-choice questions
- Add answer options
- Automatic answer evaluation
- Calculate obtained marks
- Display Pass/Fail results

**Certificate Generation**
- Generate PDF certificates
- Generate unique certificate numbers
- Store certificate details in MySQL
- Allow eligible students to download certificates

## 🗄️ Database

The project uses MySQL as its database.

Main database tables include:

- courses
- students
- course_modules
- module_resources
- video_resources
- assignments
- assignment_questions
- question_options
- assignment_resources
- student_module_progress
- student_assignment_submissions
- final_exams
- final_exam_questions
- final_exam_options
- student_exam_results
- student_certificates

## 📂 Project Structure

```text
arivu-nest-lms-prototype/
│
├── student_module/
│   ├── app.py
│   ├── db.py
│   │
│   ├── routes/
│   ├── templates/
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   │
│   ├── database/
│   │
│   └── uploads/
│       ├── assignments/
│       └── certificates/
│
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### Step 1: Clone the Repository

```bash
git clone <repository-url>
```

### Step 2: Navigate to the Project Folder

```bash
cd arivu-nest-lms-prototype
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**
```bash
venv\Scripts\activate
```

### Step 4: Install Required Packages

```bash
pip install flask mysql-connector-python flask-login werkzeug reportlab python-dotenv
```

### Step 5: Configure MySQL

- Install and open MySQL Workbench.
- Create a database named `arivu_nest_lms`.
- Execute the project's database table creation SQL scripts.

### Step 6: Configure Environment Variables

Create a `.env` file in the project root directory.

```env
MYSQL_PASSWORD=your_mysql_password
```

Do not upload your `.env` file or database password to GitHub.

### Step 7: Run the Application

```bash
python student_module/app.py
```

Open the local Flask application in your browser using the address displayed in the terminal.

## 🔐 Security Features

- Password hashing using Werkzeug.
- Session-based student authentication.
- Role-based admin access.
- Environment variables for database credentials.

## 🚀 Future Enhancements

- Improved user interface.
- Video-based learning integration.
- Advanced student progress reports.
- Certificate verification.
- Enhanced admin dashboard.
- Complete integration of all project modules.

## 👩‍💻 Project Development

**Project Name:** Arivu Nest LMS  
**Project Type:** Learning Management System  
**Backend:** Python Flask  
**Database:** MySQL  
**Version Control:** GitHub

## 📌 Conclusion

Arivu Nest LMS aims to make online learning more organized and accessible by combining course management, student learning, assignment evaluation, examinations, and certificate generation in a single platform.
```


