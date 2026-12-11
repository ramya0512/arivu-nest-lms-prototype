Arivu Nest LMS – Student & Certificate Module

Project Overview

Arivu Nest LMS is a Learning Management System (LMS) designed to provide students with an online learning platform.

This module focuses on student registration, course access, daily lessons, assignment submissions, examinations, and automatic certificate generation.

Features

1. Student Registration – Students can create a new account.
2. Student Login – Secure login with password verification.
3. Course Access – Students can view available courses.
4. Daily Lessons – Students can access course modules and lessons.
5. Sequential Module Completion – Students complete modules in sequence.
6. Assignment Submission – Students can submit their assignments.
7. Marks and Feedback – Admin can provide marks and feedback.
8. Final MCQ Examination – Students can attend the final examination.
9. Automatic Result Calculation – Exam results are calculated automatically.
10. PDF Certificate Generation – Students who pass the final examination can generate and download their certificates.

Technologies Used

- Python
- Flask
- MySQL
- HTML
- CSS
- Werkzeug
- ReportLab
- Gunicorn
- Render

Project Structure
Project Structure

arivu-nest-lms-prototype
  |-- student_module
  |     |-- __init__.py
  |     |-- app.py
  |     |-- db.py
  |     |-- requirements.txt
  |     |-- .gitignore
  |     |-- uploads
  |           |-- certificates
  |
  |-- isrgrootx1.pem
  |-- .gitignore
  |-- README.md

Installation and Setup

1. Clone the Repository

git clone https://github.com/ramya0513/arivu-nest-lms-prototype.git

2. Install Dependencies

pip install -r student_module/requirements.txt

3. Configure Database

Create a ".env" file and configure the following database details:

MYSQL_HOST=your_host
MYSQL_USER=your_username
MYSQL_PASSWORD=your_password
MYSQL_PORT=4000
MYSQL_DATABASE=your_database
MYSQL_SSL_CA=isrgrootx1.pem

Replace the sample values with your actual database credentials.

Important: Never upload your ".env" file or database password to GitHub.

4. Run the Application

python -m student_module.app

Deployment

The application is deployed using Render.

Project Objective

The main objective of this module is to provide students with a simple online learning experience, including course access, assignment submission, examinations, and certificate generation.

Project Status

Student & Certificate Module – Completed Successfully.

The assigned functionalities have been implemented, tested, and deployed.
