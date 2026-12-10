from flask import Flask, request, redirect, session, render_template_string, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection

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
                SELECT student_id, student_name, password_hash
                FROM students
                WHERE email = %s
            """, (email,))

            student = cursor.fetchone()

            if student and check_password_hash(
                student["password_hash"], password
            ):

                session["student_id"] = student["student_id"]
                session["student_name"] = student["student_name"]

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
if __name__ == "__main__":
    app.run(debug=True)