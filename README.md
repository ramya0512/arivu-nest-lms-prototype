Arivu Nest LMS – Student & Certificate Module

📌 Project Description

The Student & Certificate Module is a part of the Arivu Nest Learning Management System (LMS).

This module helps students register, log in, access courses, view daily lessons, track their learning progress, and submit assignments online.

🛠️ Technologies Used

- Python
- Flask
- MySQL
- HTML
- CSS
- JavaScript
- Werkzeug
- Python-dotenv

✨ Features Implemented

1. Student Registration

- Students can create a new account.
- Passwords are stored securely using password hashing.

2. Student Login

- Registered students can log in.
- Session-based authentication is used.

3. Student Dashboard

- Students can access their dashboard.
- Available courses are displayed.

4. Daily Lessons

- Students can view course modules.
- Lessons are organized by day.
- Students can mark completed modules.

5. Assignment Submission

- Students can view available assignments.
- Assignment details are displayed.
- Students can upload assignment files.
- Submitted assignments are stored in the database.

🗄️ Database

Database Name: "arivu_nest_lms"

MySQL is used to store:

- Student details
- Course details
- Course modules
- Assignment details
- Student progress
- Assignment submissions

📂 Project Structure

ArivuNest-LMS/
│
├── .gitignore
├── .env
│
└── student_module/
    ├── app.py
    ├── db.py
    │
    ├── routes/
    ├── templates/
    │   └── assignments.html
    │
    ├── static/
    │   ├── css/
    │   └── js/
    │
    ├── uploads/
    │   ├── assignments/
    │   └── certificates/
    │
    └── database/

⚙️ Installation and Setup

Step 1: Install Dependencies

pip install flask mysql-connector-python flask-login werkzeug reportlab python-dotenv

Step 2: Configure Environment Variables

Create a ".env" file in the project root directory.

MYSQL_PASSWORD=your_mysql_password

Replace the placeholder with your local MySQL password.

Step 3: Configure MySQL

- Open MySQL Workbench.
- Create the database "arivu_nest_lms".
- Execute the required table creation queries.

Step 4: Run the Application

Navigate to the project directory and execute:

python student_module/app.py

Open your browser and visit:

http://127.0.0.1:5000/

👩‍💻 Project Contribution

Module: Student & Certificate Module
Project: Arivu Nest LMS
Role: Student Module Developer

📌 Project Status

The student registration, login, dashboard, course module viewing, lesson completion, and assignment submission features have been implemented and tested locally.

Additional features such as final examination, automatic grading, and PDF certificate generation are planned for further development.
