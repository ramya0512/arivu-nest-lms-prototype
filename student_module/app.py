from flask import Flask, request, redirect, session, render_template_string, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from .db import get_db_connection
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from flask import send_file
from datetime import datetime
import os
import uuid

app = Flask(__name__)

app.secret_key = "arivu_nest_student_secret_key"


# COMMON HTML DESIGN
STYLE = """
<style>
body {
    font-family: Arial;
    background-color: #f2f4f8;
    text-align: center;
    padding: 40px;
}
.container {
    background: white;
    padding: 30px;
    max-width: 400px;
    margin: auto;
    border-radius: 12px;
}
input {
    width: 90%;
    padding: 12px;
    margin: 10px;
}
button {
    padding: 12px 25px;
    background: #2563eb;
    color: white;
    border: none;
    cursor: pointer;
}
a {
    display: block;
    margin: 15px;
}
</style>
"""


# HOME PAGE
@app.route("/")
def home():
    return render_template_string("""
    {{ style|safe }}
    <div class="container">
        <h1>Welcome to Arivu Nest LMS</h1>
        <a href="/register">Student Registration</a>
        <a href="/login">Student Login</a>
    </div>
    """, style=STYLE)


# STUDENT REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["student_name"].strip()
        email = request.form["email"].strip()
        phone = request.form["phone"].strip()
        password = request.form["password"]

        if not name or not email or not password:
            return "Please fill all required fields."

        password_hash = generate_password_hash(password)

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                "SELECT student_id FROM students WHERE email = %s",
                (email,)
            )

            existing_student = cursor.fetchone()

            if existing_student:
                return "Email already registered. Please login."

            cursor.execute("""
                INSERT INTO students
                (student_name, email, phone, password_hash)
                VALUES (%s, %s, %s, %s)
            """, (name, email, phone, password_hash))

            connection.commit()

            return redirect(url_for("login"))

        except Exception as error:
            return f"Registration error: {error}"

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template_string("""
    {{ style|safe }}
    <div class="container">
        <h2>Student Registration</h2>

        <form method="POST">
            <input type="text" name="student_name"
                   placeholder="Student Name" required>

            <input type="email" name="email"
                   placeholder="Email" required>

            <input type="text" name="phone"
                   placeholder="Phone Number">

            <input type="password" name="password"
                   placeholder="Password" required>

            <button type="submit">Register</button>
        </form>

        <a href="/login">Already registered? Login</a>
        <a href="/">Home</a>
    </div>
    """, style=STYLE)


# STUDENT LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip()
        password = request.form["password"]

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT student_id, student_name, password_hash, role
                FROM students
                WHERE email = %s
            """, (email,))

            student = cursor.fetchone()

            if student and check_password_hash(
                student["password_hash"], password
            ):

                session["student_id"] = student["student_id"]
                session["student_name"] = student["student_name"]
                session["role"] = student["role"]

                return redirect(url_for("dashboard"))

            return "Invalid email or password."

        except Exception as error:
            return f"Login error: {error}"

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template_string("""
    {{ style|safe }}
    <div class="container">
        <h2>Student Login</h2>

        <form method="POST">
            <input type="email" name="email"
                   placeholder="Email" required>

            <input type="password" name="password"
                   placeholder="Password" required>

            <button type="submit">Login</button>
        </form>

        <a href="/register">Create New Account</a>
        <a href="/">Home</a>
    </div>
    """, style=STYLE)


# STUDENT DASHBOARD
@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect(url_for("login"))
    if session.get("role") != "admin":
        return "Access Denied! Admin Only.",403
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT course_name, description, duration, course_format
            FROM courses
        """)

        courses = cursor.fetchall()

    except Exception as error:
        return f"Error loading courses: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render_template_string("""
    {{ style|safe }}

    <div class="container">

        <h1>Student Dashboard</h1>

        <h3>Welcome, {{ name }}!</h3>

        <h2>Available Courses</h2>

        {% for course in courses %}

        <div style="border:1px solid #ccc; padding:15px; margin:15px;">

            <h3>
    <a href="{{ url_for('course_modules', course_name=course.course_name) }}">
        {{ course.course_name }}
    </a>
</h3>

            <p>{{ course.description }}</p>

            <p>Duration: {{ course.duration }}</p>

            <p>Format: {{ course.course_format }}</p>

        </div>

        {% else %}

        <p>No courses available.</p>

        {% endfor %}

        <a href="/logout">Logout</a>

    </div>

    """, style=STYLE,
         name=session["student_name"],
         courses=courses)


# COURSE MODULES
@app.route("/course/<course_name>")
def course_modules(course_name):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT
                cm.module_id,
                cm.day_number,
                cm.module_name,
                cm.description,
                COALESCE(smp.is_completed, 0) AS is_completed,

                CASE
                    WHEN cm.day_number = 1 THEN 1

                    WHEN EXISTS (
                        SELECT 1
                        FROM course_modules prev
                        JOIN student_module_progress prevp
                        ON prev.module_id = prevp.module_id
                        WHERE prev.course_name = cm.course_name
                        AND prev.day_number = cm.day_number - 1
                        AND prevp.student_id = %s
                        AND prevp.is_completed = TRUE
                    ) THEN 1

                    ELSE 0
                END AS is_unlocked

            FROM course_modules cm

            LEFT JOIN student_module_progress smp
            ON cm.module_id = smp.module_id
            AND smp.student_id = %s

            WHERE cm.course_name = %s
            ORDER BY cm.day_number
        """, (session["student_id"], session["student_id"], course_name))

        modules = cursor.fetchall()

    except Exception as error:
        return f"Error loading modules: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render_template_string("""
    {{ style|safe }}

    <div class="container">

        <h1>{{ course_name }}</h1>
        <h2>Daily Lessons</h2>
        <a href="{{ url_for('view_assignments', course_name=course_name) }}">
    View Assignments
</a>
<br><br>

        {% for module in modules %}

        <div style="border:1px solid #ccc; padding:15px; margin:15px;">

            <h3>Day {{ module.day_number }}</h3>

            <h4>{{ module.module_name }}</h4>

            <p>{{ module.description }}</p>
            {% if module.is_completed %}

    <p>✅ Completed</p>

{% elif module.is_unlocked %}

    <form method="POST"
          action="{{ url_for('complete_module', module_id=module.module_id) }}">
        <button type="submit">Mark as Completed</button>
    </form>

{% else %}

    <p>🔒 Locked - Complete the previous day first.</p>

{% endif %}

        </div>

        {% else %}

        <p>No lessons available.</p>

        {% endfor %}

        <a href="/dashboard">Back to Dashboard</a>

    </div>
    """, style=STYLE, course_name=course_name, modules=modules)


# MARK MODULE AS COMPLETED
@app.route("/complete/<int:module_id>", methods=["POST"])
def complete_module(module_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO student_module_progress
            (student_id, module_id, is_completed, completed_at)
            VALUES (%s, %s, TRUE, NOW())
            ON DUPLICATE KEY UPDATE
            is_completed = TRUE,
            completed_at = NOW()
        """, (session["student_id"], module_id))

        connection.commit()

    except Exception as error:
        return f"Completion error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(request.referrer or url_for("dashboard"))

@app.route("/assignments/<course_name>")
def view_assignments(course_name):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT assignment_id, title, description, day_number
        FROM assignments
        WHERE course_name = %s
        ORDER BY day_number
    """, (course_name,))

    assignments = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template_string(
    """
    <h1>My Assignments</h1>
    {% for assignment in assignments %}
        <h2>{{ assignment.title }}</h2>
        <p>{{ assignment.description }}</p>
        <p>Day: {{ assignment.day_number }}</p>

        <form method="POST"
              action="{{ url_for('submit_assignment', assignment_id=assignment.assignment_id) }}"
              enctype="multipart/form-data">
            <input type="file" name="assignment_file" required>
            <button type="submit">Submit Assignment</button>
        </form>
    {% endfor %}
    """,
    assignments=assignments
)


# STUDENT LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# RUN FLASK APPLICATION

import os
from werkzeug.utils import secure_filename
@app.route("/assignment/<int:assignment_id>/submit", methods=["POST"])
def submit_assignment(assignment_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    if "assignment_file" not in request.files:
        return "No file selected!"

    file = request.files["assignment_file"]

    if file.filename == "":
        return "Please select a file!"

    if file:
        filename = secure_filename(file.filename)

        upload_folder = os.path.join(
            os.path.dirname(__file__),
            "uploads",
            "assignments"
        )

        os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join(upload_folder, filename)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                SELECT assignment_id
                FROM assignments
                WHERE assignment_id = %s
            """, (assignment_id,))

            assignment = cursor.fetchone()

            if not assignment:
                return "Assignment not found!"

            file.save(file_path)

            cursor.execute("""
                INSERT INTO student_assignment_submissions
                (student_id, assignment_id, file_name,
                 file_path, status)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                session["student_id"],
                assignment_id,
                filename,
                file_path,
                "Submitted"
            ))

            connection.commit()

        finally:
            cursor.close()
            connection.close()

        return "Assignment Submitted Successfully!"

    return "Upload failed!"

@app.route("/admin/assignments")
def admin_assignments():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return "Access Denied!", 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM student_assignment_submissions
        """)

        submissions = cursor.fetchall()

        return render_template_string("""
            <h2>Submitted Assignments</h2>

            {% for item in submissions %}
                <hr>

                <p>Submission ID: {{ item.submission_id }}</p>
                <p>File: {{ item.file_name }}</p>
                <p>Status: {{ item.status }}</p>

                <form method="POST"
                action="{{ url_for('grade_assignment', submission_id=item.submission_id) }}">

                    <label>Marks:</label>
                    <input type="number" name="marks"
                    min="0" max="100" required>

                    <br><br>

                    <label>Feedback:</label>
                    <textarea name="feedback" required></textarea>

                    <br><br>

                    <button type="submit">Submit Marks</button>

                </form>

            {% endfor %}
        """, submissions=submissions)

    finally:
        cursor.close()
        connection.close()
@app.route("/assignment/<int:submission_id>/grade", methods=["POST"])
def grade_assignment(submission_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    marks = request.form.get("marks")
    feedback = request.form.get("feedback")

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE student_assignment_submissions
            SET marks = %s, feedback = %s
            WHERE submission_id = %s
        """, (marks, feedback, submission_id))

        connection.commit()

        if cursor.rowcount == 0:
            return "Submission not found!"

        return "Marks and Feedback Updated Successfully!"

    finally:
        cursor.close()
        connection.close()
@app.route("/admin/create-exam", methods=["GET", "POST"])
def create_exam():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    if request.method == "POST":

        course_name = request.form.get("course_name")
        exam_title = request.form.get("exam_title")
        total_marks = request.form.get("total_marks")
        pass_marks = request.form.get("pass_marks")

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO final_exams
                (course_name, exam_title, total_marks, pass_marks)
                VALUES (%s, %s, %s, %s)
            """, (course_name, exam_title, total_marks, pass_marks))

            connection.commit()

            return "Final Exam Created Successfully!"

        finally:
            cursor.close()
            connection.close()

    return render_template_string("""
        <h2>Create Final Exam</h2>

        <form method="POST">

            <label>Course Name:</label>
            <input type="text" name="course_name" required>

            <br><br>

            <label>Exam Title:</label>
            <input type="text" name="exam_title" required>

            <br><br>

            <label>Total Marks:</label>
            <input type="number" name="total_marks" required>

            <br><br>

            <label>Pass Marks:</label>
            <input type="number" name="pass_marks" required>

            <br><br>

            <button type="submit">Create Exam</button>

        </form>
    """)
@app.route("/admin/add-question", methods=["GET", "POST"])
def add_exam_question():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        if request.method == "POST":

            exam_id = request.form.get("exam_id")
            question_text = request.form.get("question_text")
            marks = request.form.get("marks")

            cursor.execute("""
                INSERT INTO final_exam_questions
                (exam_id, question_text, marks)
                VALUES (%s, %s, %s)
            """, (exam_id, question_text, marks))

            connection.commit()

            return "Question Added Successfully!"

        cursor.execute("""
            SELECT exam_id, exam_title
            FROM final_exams
        """)

        exams = cursor.fetchall()

        return render_template_string("""
            <h2>Add Exam Question</h2>

            <form method="POST">

                <label>Select Exam:</label>

                <select name="exam_id" required>
                    {% for exam in exams %}
                        <option value="{{ exam.exam_id }}">
                            {{ exam.exam_title }}
                        </option>
                    {% endfor %}
                </select>

                <br><br>

                <label>Question:</label>
                <textarea name="question_text" required></textarea>

                <br><br>

                <label>Marks:</label>
                <input type="number" name="marks"
                min="1" required>

                <br><br>

                <button type="submit">Add Question</button>

            </form>
        """, exams=exams)

    finally:
        cursor.close()
        connection.close()
@app.route("/admin/add-options", methods=["GET", "POST"])
def add_exam_options():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return "Access Denied! Admin Only.", 403

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        if request.method == "POST":

            question_id = request.form.get("question_id")
            options = [
                request.form.get("option1"),
                request.form.get("option2"),
                request.form.get("option3"),
                request.form.get("option4")
            ]

            correct_option = int(request.form.get("correct_option"))

            cursor.executemany("""
                INSERT INTO final_exam_options
                (question_id, option_text, is_correct)
                VALUES (%s, %s, %s)
            """, [
                (question_id, option, 1 if index == correct_option else 0)
                for index, option in enumerate(options, start=1)
            ])

            connection.commit()

            return "MCQ Options Added Successfully!"

        cursor.execute("""
            SELECT question_id, question_text
            FROM final_exam_questions
        """)

        questions = cursor.fetchall()

        return render_template_string("""
            <h2>Add MCQ Options</h2>

            <form method="POST">

                <label>Select Question:</label>

                <select name="question_id" required>
                    {% for question in questions %}
                        <option value="{{ question.question_id }}">
                            {{ question.question_text }}
                        </option>
                    {% endfor %}
                </select>

                <br><br>

                <label>Option 1:</label>
                <input type="text" name="option1" required>

                <br><br>

                <label>Option 2:</label>
                <input type="text" name="option2" required>

                <br><br>

                <label>Option 3:</label>
                <input type="text" name="option3" required>

                <br><br>

                <label>Option 4:</label>
                <input type="text" name="option4" required>

                <br><br>

                <label>Correct Option:</label>

                <select name="correct_option" required>
                    <option value="1">Option 1</option>
                    <option value="2">Option 2</option>
                    <option value="3">Option 3</option>
                    <option value="4">Option 4</option>
                </select>

                <br><br>

                <button type="submit">Save Options</button>

            </form>
        """, questions=questions)

    finally:
        cursor.close()
        connection.close()
@app.route("/student/exams")
def student_exams():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT exam_id, course_name, exam_title,
                   total_marks, pass_marks
            FROM final_exams
        """)

        exams = cursor.fetchall()

        return render_template_string("""
            <h2>Available Final Exams</h2>

            {% if exams %}
                {% for exam in exams %}
                    <hr>

                    <h3>{{ exam.exam_title }}</h3>

                    <p>Course: {{ exam.course_name }}</p>
                    <p>Total Marks: {{ exam.total_marks }}</p>
                    <p>Pass Marks: {{ exam.pass_marks }}</p>

                    <a href="{{ url_for('view_exam',
                    exam_id=exam.exam_id) }}">
                        View Exam
                    </a>
                {% endfor %}
            {% else %}
                <p>No exams available.</p>
            {% endif %}
        """, exams=exams)

    finally:
        cursor.close()
        connection.close()
@app.route("/student/exam/<int:exam_id>")
def view_exam(exam_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM final_exams
            WHERE exam_id = %s
        """, (exam_id,))

        exam = cursor.fetchone()

        if not exam:
            return "Exam Not Found!"

        cursor.execute("""
            SELECT *
            FROM final_exam_questions
            WHERE exam_id = %s
        """, (exam_id,))

        questions = cursor.fetchall()

        for question in questions:
            cursor.execute("""
                SELECT option_id, option_text
                FROM final_exam_options
                WHERE question_id = %s
            """, (question["question_id"],))

            question["options"] = cursor.fetchall()

        return render_template_string("""
            <h2>{{ exam.exam_title }}</h2>

            <p>Total Marks: {{ exam.total_marks }}</p>

            <form method="POST"
            action="{{ url_for('submit_exam', exam_id=exam.exam_id) }}">

                {% for question in questions %}

                    <hr>

                    <h3>{{ loop.index }}. {{ question.question_text }}</h3>

                    <p>Marks: {{ question.marks }}</p>

                    {% for option in question.options %}
                        <p>
                            <label>
                                <input type="radio"
                                name="question_{{ question.question_id }}"
                                value="{{ option.option_id }}">

                                {{ option.option_text }}
                            </label>
                        </p>
                    {% endfor %}

                {% endfor %}

                <button type="submit">Submit Exam</button>

            </form>
        """, exam=exam, questions=questions)

    finally:
        cursor.close()
        connection.close()
@app.route("/student/exam/<int:exam_id>/submit", methods=["POST"])
def submit_exam(exam_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT question_id, marks
            FROM final_exam_questions
            WHERE exam_id = %s
        """, (exam_id,))

        questions = cursor.fetchall()

        obtained_marks = 0
        total_marks = 0

        for question in questions:

            question_id = question["question_id"]
            selected_option = request.form.get(
                f"question_{question_id}"
            )

            total_marks += question["marks"]

            if selected_option:
                cursor.execute("""
                    SELECT is_correct
                    FROM final_exam_options
                    WHERE option_id = %s
                    AND question_id = %s
                """, (selected_option, question_id))

                answer = cursor.fetchone()

                if answer and answer["is_correct"]:
                    obtained_marks += question["marks"]

        cursor.execute("""
            SELECT pass_marks
            FROM final_exams
            WHERE exam_id = %s
        """, (exam_id,))

        exam = cursor.fetchone()

        result_status = (
            "Pass" if obtained_marks >= exam["pass_marks"]
            else "Fail"
        )

        cursor.execute("""
            INSERT INTO student_exam_results
            (student_id, exam_id, obtained_marks,
             total_marks, result_status)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            session["student_id"],
            exam_id,
            obtained_marks,
            total_marks,
            result_status
        ))

        connection.commit()

        return render_template_string("""
            <h2>Exam Submitted Successfully!</h2>

            <h3>Your Result</h3>

            <p>Obtained Marks: {{ obtained_marks }}</p>
            <p>Total Marks: {{ total_marks }}</p>
            <h3>Result: {{ result_status }}</h3>
        """,
        obtained_marks=obtained_marks,
        total_marks=total_marks,
        result_status=result_status)

    finally:
        cursor.close()
        connection.close()
@app.route("/student/results")
def student_results():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                student_exam_results.exam_id,
                final_exams.exam_title,
                student_exam_results.obtained_marks,
                student_exam_results.total_marks,
                student_exam_results.result_status,
                student_exam_results.attempted_at
            FROM student_exam_results
            JOIN final_exams
            ON student_exam_results.exam_id = final_exams.exam_id
            WHERE student_exam_results.student_id = %s
            ORDER BY student_exam_results.attempted_at DESC
        """, (session["student_id"],))

        results = cursor.fetchall()

        return render_template_string("""
            <h2>My Exam Results</h2>

            {% if results %}

                <table border="1" cellpadding="10">

                    <tr>
                        <th>Exam Name</th>
                        <th>Obtained Marks</th>
                        <th>Total Marks</th>
                        <th>Result</th>
                        <th>Attempted At</th>
                    </tr>

                    {% for result in results %}

                    <tr>
                        <td>{{ result.exam_title }}</td>
                        <td>{{ result.obtained_marks }}</td>
                        <td>{{ result.total_marks }}</td>
                        <td>{{ result.result_status }}</td>
                        <td>{{ result.attempted_at }}</td>
                    </tr>

                    {% endfor %}

                </table>

            {% else %}

                <p>No exam results available.</p>

            {% endif %}
        """, results=results)

    finally:
        cursor.close()
        connection.close()
@app.route("/student/certificate/<int:exam_id>")
def generate_certificate(exam_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        student_id = session["student_id"]

        cursor.execute("""
            SELECT r.result_status, e.course_name,
                   s.student_name
            FROM student_exam_results r
            JOIN final_exams e ON r.exam_id = e.exam_id
            JOIN students s ON r.student_id = s.student_id
            WHERE r.exam_id = %s
            AND r.student_id = %s
            ORDER BY r.attempted_at DESC
            LIMIT 1
        """, (exam_id, student_id))

        result = cursor.fetchone()

        if not result:
            return "Exam Result Not Found!"

        if result["result_status"] != "Pass":
            return "Certificate is available only for students who pass!"

        course_name = result["course_name"]

        cursor.execute("""
            SELECT certificate_number, certificate_path
            FROM student_certificates
            WHERE student_id = %s AND course_name = %s
        """, (student_id, course_name))

        existing = cursor.fetchone()

        if existing and os.path.exists(existing["certificate_path"]):
            return send_file(
                existing["certificate_path"],
                as_attachment=True
            )

        certificate_number = (
            "AN-" + uuid.uuid4().hex[:10].upper()
        )

        certificate_folder = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "uploads",
            "certificates"
        )

        os.makedirs(certificate_folder, exist_ok=True)

        file_path = os.path.join(
            certificate_folder,
            certificate_number + ".pdf"
        )

        pdf = canvas.Canvas(file_path, pagesize=A4)

        width, height = A4

        pdf.setTitle("Arivu Nest Certificate")

        pdf.setFont("Helvetica-Bold", 25)
        pdf.drawCentredString(
            width / 2, height - 150, "ARIVU NEST"
        )

        pdf.setFont("Helvetica-Bold", 22)
        pdf.drawCentredString(
            width / 2, height - 220, "CERTIFICATE OF COMPLETION"
        )

        pdf.setFont("Helvetica", 16)
        pdf.drawCentredString(
            width / 2, height - 290, "This certificate is proudly presented to"
        )

        pdf.setFont("Helvetica-Bold", 24)
        pdf.drawCentredString(
            width / 2, height - 350, result["student_name"]
        )

        pdf.setFont("Helvetica", 16)
        pdf.drawCentredString(
            width / 2, height - 410, "For successfully completing"
        )

        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawCentredString(
            width / 2, height - 450, course_name
        )

        pdf.setFont("Helvetica", 12)
        pdf.drawCentredString(
            width / 2, height - 520,
            "Certificate No: " + certificate_number
        )

        pdf.drawCentredString(
            width / 2, height - 550,
            "Issue Date: " + datetime.now().strftime("%d-%m-%Y")
        )

        pdf.save()

        cursor.execute("""
            INSERT INTO student_certificates
            (student_id, course_name, certificate_number,
             certificate_path, issued_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            student_id,
            course_name,
            certificate_number,
            file_path,
            datetime.now().date()
        ))

        connection.commit()

        return send_file(file_path, as_attachment=True)

    finally:
        cursor.close()
        connection.close()
if __name__ == "__main__":
    app.run(debug=True)

