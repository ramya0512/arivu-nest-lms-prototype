from flask import (
    Flask, render_template, render_template_string,
    request, redirect, url_for, send_from_directory
)
import mysql.connector
import os
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 250 * 1024 * 1024

# ==========================================
# SETTINGS
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

MODULE_FOLDER = os.path.join(UPLOAD_FOLDER, "modules")

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "arivu_nest_lms")
    )
VIDEO_FOLDER = os.path.join(UPLOAD_FOLDER, "videos")
AUDIO_FOLDER = os.path.join(UPLOAD_FOLDER, "audio")
ASSIGNMENT_FOLDER = os.path.join(UPLOAD_FOLDER, "assignments")

for folder in [
    MODULE_FOLDER, VIDEO_FOLDER, AUDIO_FOLDER, ASSIGNMENT_FOLDER
]:
    os.makedirs(folder, exist_ok=True)

DURATIONS = [
    "Daily", "Weekly", "7 Days",
    "1 Month", "3 Months", "4 Months"
]

FORMATS = ["Online", "Offline"]

DURATION_DAYS = {
    "Daily": 1,
    "Weekly": 7,
    "7 Days": 7,
    "1 Month": 30,
    "3 Months": 90,
    "4 Months": 120
}

VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".m4a"}


# ==========================================
# DATABASE CONNECTION
# ==========================================


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "arivu_nest_lms")
    )

# ==========================================
# DATABASE TABLE CREATION
# ==========================================

def create_base_tables(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            course_id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            description TEXT,
            duration VARCHAR(100),
            course_format VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INT AUTO_INCREMENT PRIMARY KEY,
            student_name VARCHAR(255) NOT NULL,
            email VARCHAR(255),
            phone VARCHAR(20),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("SHOW COLUMNS FROM courses")
    course_columns = [row[0] for row in cursor.fetchall()]

    if "description" not in course_columns:
        cursor.execute(
            "ALTER TABLE courses ADD COLUMN description TEXT"
        )

    if "duration" not in course_columns:
        cursor.execute(
            "ALTER TABLE courses ADD COLUMN duration VARCHAR(100)"
        )

    if "course_format" not in course_columns:
        cursor.execute(
            "ALTER TABLE courses ADD COLUMN course_format VARCHAR(50)"
        )

    cursor.execute("SHOW COLUMNS FROM students")
    student_columns = [row[0] for row in cursor.fetchall()]

    if "phone" not in student_columns:
        cursor.execute(
            "ALTER TABLE students ADD COLUMN phone VARCHAR(20)"
        )


def get_db_connection_initialized():
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        create_base_tables(cursor)
        conn.commit()
    except Exception:
        conn.rollback()
        cursor.close()
        conn.close()
        raise

    cursor.close()
    return conn


def create_modules_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS course_modules (
            module_id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            duration VARCHAR(100) NOT NULL,
            course_format VARCHAR(50) NOT NULL,
            day_number INT NOT NULL,
            module_name VARCHAR(255) NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def create_module_resources_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS module_resources (
            resource_id INT AUTO_INCREMENT PRIMARY KEY,
            module_id INT NOT NULL,
            original_file_name VARCHAR(255) NOT NULL,
            stored_file_name VARCHAR(255) NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def create_video_resources_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS video_resources (
            resource_id INT AUTO_INCREMENT PRIMARY KEY,
            module_id INT NOT NULL,
            original_file_name VARCHAR(255) NOT NULL,
            stored_file_name VARCHAR(255) NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def create_assignment_resources_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            assignment_id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            duration VARCHAR(100) NOT NULL,
            course_format VARCHAR(50) NOT NULL,
            day_number INT NOT NULL,
            title VARCHAR(255) NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignment_questions (
            question_id INT AUTO_INCREMENT PRIMARY KEY,
            assignment_id INT NOT NULL,
            question_text TEXT NOT NULL,
            audio_file VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS question_options (
            option_id INT AUTO_INCREMENT PRIMARY KEY,
            question_id INT NOT NULL,
            option_text TEXT NOT NULL,
            is_correct BOOLEAN DEFAULT FALSE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignment_resources (
            resource_id INT AUTO_INCREMENT PRIMARY KEY,
            assignment_id INT NOT NULL,
            original_file_name VARCHAR(255) NOT NULL,
            stored_file_name VARCHAR(255) NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


# ==========================================
# DATABASE HELPERS
# ==========================================

def get_courses(cursor):
    cursor.execute("""
        SELECT DISTINCT course_name
        FROM courses
        WHERE course_name IS NOT NULL
        ORDER BY course_name
    """)
    return cursor.fetchall()


def get_module_choices(cursor):
    create_modules_table(cursor)

    cursor.execute("""
        SELECT
            module_id,
            course_name,
            duration,
            course_format,
            day_number,
            module_name
        FROM course_modules
        WHERE module_name IS NOT NULL
          AND module_name != ''
        ORDER BY module_name ASC
    """)

    return cursor.fetchall()


def validate_assignment_day(duration, day_number):
    return (
        duration in DURATIONS
        and day_number.isdigit()
        and 1 <= int(day_number) <= DURATION_DAYS[duration]
    )


# ==========================================
# FILE HELPERS
# ==========================================

def save_pdf_file(file, folder):
    if not file or not file.filename:
        raise ValueError("Please select a PDF file.")

    original_name = secure_filename(file.filename)

    if not original_name or not original_name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are allowed.")

    stored_name = f"{uuid.uuid4().hex}.pdf"

    os.makedirs(folder, exist_ok=True)
    file.save(os.path.join(folder, stored_name))

    return original_name, stored_name


def save_video_file(file):
    if not file or not file.filename:
        raise ValueError("Please select a video file.")

    original_name = secure_filename(file.filename)
    extension = os.path.splitext(original_name)[1].lower()

    if extension not in VIDEO_EXTENSIONS:
        raise ValueError("Only MP4, MOV and WEBM videos are allowed.")

    stored_name = f"{uuid.uuid4().hex}{extension}"

    os.makedirs(VIDEO_FOLDER, exist_ok=True)
    file.save(os.path.join(VIDEO_FOLDER, stored_name))

    return original_name, stored_name


def save_audio_file(file):
    if not file or not file.filename:
        return None

    original_name = secure_filename(file.filename)
    extension = os.path.splitext(original_name)[1].lower()

    if extension not in AUDIO_EXTENSIONS:
        raise ValueError("Unsupported audio file format.")

    stored_name = f"{uuid.uuid4().hex}{extension}"

    os.makedirs(AUDIO_FOLDER, exist_ok=True)
    file.save(os.path.join(AUDIO_FOLDER, stored_name))

    return stored_name


def delete_stored_file(folder, filename):
    if not filename:
        return

    safe_name = os.path.basename(filename)
    file_path = os.path.join(folder, safe_name)

    if os.path.isfile(file_path):
        os.remove(file_path)


# ==========================================
# DASHBOARD
# ==========================================


@app.route("/")
def dashboard():
    print("DASHBOARD ROUTE STARTED")

    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_modules_table(cursor)
        create_module_resources_table(cursor)
        create_video_resources_table(cursor)
        create_assignment_resources_table(cursor)
        conn.commit()

        rows = get_courses(cursor)

        cursor.execute("""
            SELECT course_name, duration, course_format,
                   day_number, module_name, description
            FROM course_modules
            ORDER BY day_number
        """)
        saved_modules = cursor.fetchall()

        modules_by_key = {}

        for module in saved_modules:
            key = (
                module["course_name"].strip().casefold(),
                module["duration"].strip().casefold(),
                module["course_format"].strip().casefold()
            )
            modules_by_key.setdefault(key, []).append(module)

        courses = []

        for row in rows:
            name = (row["course_name"] or "").strip()

            if not name:
                continue

            duration_list = []

            for duration in DURATIONS:
                format_list = []

                for course_format in FORMATS:
                    key = (
                        name.casefold(),
                        duration.casefold(),
                        course_format.casefold()
                    )

                    saved = modules_by_key.get(key, [])
                    modules_by_day = {}

                    for module in saved:
                        day = int(module["day_number"])
                        modules_by_day.setdefault(day, []).append(module)

                    total_days = max(
                        DURATION_DAYS[duration],
                        max(modules_by_day.keys(), default=0)
                    )

                    days = [
                        {
                            "day_number": day,
                            "modules": modules_by_day.get(day, [])
                        }
                        for day in range(1, total_days + 1)
                    ]

                    format_list.append({
                        "format": course_format,
                        "days": days
                    })

                duration_list.append({
                    "duration": duration,
                    "formats": format_list
                })

            courses.append({
                "course_name": name,
                "durations": duration_list
            })

        cursor.execute("""
            SELECT COUNT(*) AS total_students FROM students
        """)
        total_students = cursor.fetchone()["total_students"]

        total_courses = len(courses)

        return render_template(
            "dashboard.html",
            courses=courses,
            total_courses=total_courses,
            active_courses=total_courses,
            total_students=total_students
        )

    except Exception as err:
        import traceback
        traceback.print_exc()
        return f"Dashboard Error: {err}", 500

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

# ==========================================
# CREATE COURSE
# ==========================================

@app.route("/create-course", methods=["GET", "POST"])
def create_course():
    if request.method == "POST":
        course_name = request.form.get("course_name", "").strip()
        description = request.form.get("description", "").strip()

        if not course_name:
            return "Please enter a course name."

        conn = None
        cursor = None

        try:
            conn = get_db_connection_initialized()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("SELECT course_name FROM courses")
            existing_courses = cursor.fetchall()

            for row in existing_courses:
                if (
                    (row["course_name"] or "").strip().casefold()
                    == course_name.casefold()
                ):
                    return """
                        <h2>This course already exists!</h2>
                        <a href="/">Go to Dashboard</a>
                    """

            values = [
                (course_name, description, duration, course_format)
                for duration in DURATIONS
                for course_format in FORMATS
            ]

            insert_cursor = conn.cursor()

            insert_cursor.executemany("""
                INSERT INTO courses
                (course_name, description, duration, course_format)
                VALUES (%s, %s, %s, %s)
            """, values)

            conn.commit()
            insert_cursor.close()

            return redirect(url_for("dashboard"))

        except mysql.connector.Error as err:
            if conn:
                conn.rollback()
            return f"Database Error: {err}"

        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

    return render_template("create_course.html")


# ==========================================
# ADD STUDENT
# ==========================================

@app.route("/add-student", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        student_name = request.form.get("student_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()

        if not student_name or not email or not phone:
            return "Please fill in all student details."

        conn = None
        cursor = None

        try:
            conn = get_db_connection_initialized()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO students (student_name, email, phone)
                VALUES (%s, %s, %s)
            """, (student_name, email, phone))

            conn.commit()

            return """
                <h2>Student Added Successfully!</h2>
                <a href="/add-student">Add Another Student</a><br><br>
                <a href="/">Back to Dashboard</a>
            """

        except mysql.connector.Error as err:
            if conn:
                conn.rollback()
            return f"Database Error: {err}"

        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

    return render_template("add_student.html")


# ==========================================
# MANAGE MODULES
# ==========================================

@app.route("/manage-modules", methods=["GET", "POST"])
def manage_modules():
    conn = None
    cursor = None
    message = ""

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_modules_table(cursor)
        create_module_resources_table(cursor)
        create_video_resources_table(cursor)
        conn.commit()

        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            duration = request.form.get("duration", "").strip()
            course_format = request.form.get("course_format", "").strip()
            day_number = request.form.get("day_number", "").strip()
            module_name = request.form.get("module_name", "").strip()
            description = request.form.get("description", "").strip()

            if not all([
                course_name, duration, course_format,
                day_number, module_name
            ]):
                message = "Please fill all required fields."

            elif (
                duration not in DURATIONS
                or course_format not in FORMATS
            ):
                message = "Invalid duration or learning mode."

            elif (
                not day_number.isdigit()
                or int(day_number) < 1
                or int(day_number) > DURATION_DAYS[duration]
            ):
                message = "Please enter a valid day number."

            else:
                cursor.execute("""
                    INSERT INTO course_modules
                    (course_name, duration, course_format,
                     day_number, module_name, description)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    course_name, duration, course_format,
                    int(day_number), module_name, description
                ))

                conn.commit()
                message = "Module Created Successfully!"

        courses = get_courses(cursor)

        cursor.execute("""
            SELECT * FROM course_modules
            ORDER BY course_name, duration, course_format, day_number
        """)
        modules = cursor.fetchall()

        return render_template(
            "manage_modules.html",
            courses=courses,
            modules=modules,
            durations=DURATIONS,
            formats=FORMATS,
            message=message
        )

    except mysql.connector.Error as err:
        if conn and conn.is_connected():
            conn.rollback()
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# UPLOAD MODULE PDF
# ==========================================

@app.route("/upload-module-pdf", methods=["GET", "POST"])
def upload_module_pdf():
    conn = None
    cursor = None
    message = ""

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        # IMPORTANT: Create the module table before loading dropdown.
        create_modules_table(cursor)
        create_module_resources_table(cursor)
        conn.commit()

        if request.method == "POST":
            module_id = request.form.get("module_id", "").strip()
            pdf_file = request.files.get("pdf_file")

            if not module_id or not pdf_file or not pdf_file.filename:
                message = "Please select a module and PDF file."
            else:
                cursor.execute("""
                    SELECT module_id FROM course_modules
                    WHERE module_id = %s
                """, (module_id,))
                module = cursor.fetchone()

                if not module:
                    message = "Selected module was not found."
                else:
                    original_name, stored_name = save_pdf_file(
                        pdf_file, MODULE_FOLDER
                    )

                    cursor.execute("""
                        INSERT INTO module_resources
                        (module_id, original_file_name, stored_file_name)
                        VALUES (%s, %s, %s)
                    """, (module_id, original_name, stored_name))

                    conn.commit()
                    return redirect(url_for("view_study_materials"))

        modules = get_module_choices(cursor)

     
        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Upload Module PDF</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {
                    font-family: Arial;
                    background: #f4f4f9;
                    padding: 30px;
                }
                .container {
                    background: white;
                    padding: 25px;
                    max-width: 650px;
                    margin: auto;
                    border-radius: 12px;
                }
                input, select, button {
                    display: block;
                    margin: 12px 0;
                    padding: 12px;
                    width: 100%;
                    box-sizing: border-box;
                }
                button {
                    background: #6846a5;
                    color: white;
                    border: 0;
                    border-radius: 6px;
                    cursor: pointer;
                }
                .message { color: green; }
            </style>
        </head>
        <body>
        <div class="container">
            <h2>Upload Module PDF</h2>
            <p class="message">{{ message }}</p>

            <form method="POST" enctype="multipart/form-data">

                <label>Select Module</label>

                <select name="module_id" required>
                    <option value="">Choose Module</option>

                    {% for m in modules %}
                    <option value="{{ m['module_id'] }}">
                        {{ m['course_name'] }} -
                        {{ m['duration'] }} -
                        {{ m['course_format'] }} -
                        Day {{ m['day_number'] }} -
                        {{ m['module_name'] }}
                    </option>
                    {% endfor %}
                </select>

                <label>Select PDF</label>
                <input type="file" name="pdf_file"
                       accept=".pdf,application/pdf" required>

                <button type="submit">Upload PDF</button>
            </form>

            <a href="/study-materials">View Study Materials</a><br><br>
            <a href="/">Back to Dashboard</a>
        </div>
        </body>
        </html>
        """, modules=modules, message=message)

    except (mysql.connector.Error, OSError, ValueError) as err:
        if conn and conn.is_connected():
            conn.rollback()
        return f"Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# UPLOAD MODULE VIDEO
# ==========================================

@app.route("/upload-module-video", methods=["GET", "POST"])
def upload_module_video():
    conn = None
    cursor = None
    message = ""

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        # IMPORTANT: Create the module table before loading dropdown.
        create_modules_table(cursor)
        create_video_resources_table(cursor)
        conn.commit()

        if request.method == "POST":
            module_id = request.form.get("module_id", "").strip()
            video_file = request.files.get("video_file")

            if not module_id or not video_file or not video_file.filename:
                message = "Please select a module and video."
            else:
                cursor.execute("""
                    SELECT module_id FROM course_modules
                    WHERE module_id = %s
                """, (module_id,))
                module = cursor.fetchone()

                if not module:
                    message = "Selected module was not found."
                else:
                    original_name, stored_name = save_video_file(
                        video_file
                    )

                    cursor.execute("""
                        INSERT INTO video_resources
                        (module_id, original_file_name, stored_file_name)
                        VALUES (%s, %s, %s)
                    """, (module_id, original_name, stored_name))

                    conn.commit()
                    return redirect(url_for("view_study_materials"))

        modules = get_module_choices(cursor)

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Upload Module Video</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {
                    font-family: Arial;
                    background: #f4f4f9;
                    padding: 30px;
                }
                .container {
                    background: white;
                    padding: 25px;
                    max-width: 650px;
                    margin: auto;
                    border-radius: 12px;
                }
                input, select, button {
                    display: block;
                    margin: 12px 0;
                    padding: 12px;
                    width: 100%;
                    box-sizing: border-box;
                }
                button {
                    background: #6846a5;
                    color: white;
                    border: 0;
                    border-radius: 6px;
                    cursor: pointer;
                }
                .message { color: green; }
            </style>
        </head>
        <body>
        <div class="container">
            <h2>Upload Module Video</h2>
            <p class="message">{{ message }}</p>

            <form method="POST" enctype="multipart/form-data">
                <label>Select Module</label>

                <select name="module_id" required>
                    <option value="">Choose Module</option>

                    {% for m in modules %}
                    <option value="{{ m['module_id'] }}">
                        {{ m['course_name'] }} -
                        {{ m['duration'] }} -
                        {{ m['course_format'] }} -
                        Day {{ m['day_number'] }} -
                        {{ m['module_name'] }}
                    </option>
                    {% endfor %}
                </select>

                <label>Select Video (MP4, MOV, WEBM)</label>

                <input type="file" name="video_file"
                       accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm"
                       required>

                <button type="submit">Upload Video</button>
            </form>

            <a href="/study-materials">View Study Materials</a><br><br>
            <a href="/">Back to Dashboard</a>
        </div>
        </body>
        </html>
        """, modules=modules, message=message)

    except (mysql.connector.Error, OSError, ValueError) as err:
        if conn and conn.is_connected():
            conn.rollback()
        return f"Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# VIEW STUDY MATERIALS
# ==========================================

@app.route("/study-materials")
def view_study_materials():
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_modules_table(cursor)
        create_module_resources_table(cursor)
        create_video_resources_table(cursor)
        conn.commit()

        cursor.execute("""
            SELECT
                r.resource_id, r.original_file_name, r.uploaded_at,
                m.course_name, m.duration, m.course_format,
                m.day_number, m.module_name,
                'PDF' AS resource_type
            FROM module_resources r
            INNER JOIN course_modules m ON r.module_id = m.module_id
        """)
        pdfs = cursor.fetchall()

        cursor.execute("""
            SELECT
                v.resource_id, v.original_file_name, v.uploaded_at,
                m.course_name, m.duration, m.course_format,
                m.day_number, m.module_name,
                'VIDEO' AS resource_type
            FROM video_resources v
            INNER JOIN course_modules m ON v.module_id = m.module_id
        """)
        videos = cursor.fetchall()

        materials = pdfs + videos
        materials.sort(
            key=lambda item: item["uploaded_at"],
            reverse=True
        )

        return render_template(
            "view_study_materials.html",
            materials=materials
        )

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# VIEW / DOWNLOAD MODULE PDF
# ==========================================

@app.route("/module-pdf/<int:resource_id>")
def view_module_pdf(resource_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_module_resources_table(cursor)

        cursor.execute("""
            SELECT stored_file_name FROM module_resources
            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "PDF not found.", 404

        return send_from_directory(
            MODULE_FOLDER,
            resource["stored_file_name"],
            as_attachment=False
        )

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/download-module-pdf/<int:resource_id>")
def download_module_pdf(resource_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_module_resources_table(cursor)

        cursor.execute("""
            SELECT original_file_name, stored_file_name
            FROM module_resources
            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "PDF not found.", 404

        return send_from_directory(
            MODULE_FOLDER,
            resource["stored_file_name"],
            as_attachment=True,
            download_name=resource["original_file_name"]
        )

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# PLAY / DOWNLOAD MODULE VIDEO
# ==========================================

@app.route("/module-video/<int:resource_id>")
def play_module_video(resource_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_video_resources_table(cursor)

        cursor.execute("""
            SELECT stored_file_name FROM video_resources
            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "Video not found.", 404

        return send_from_directory(
            VIDEO_FOLDER,
            resource["stored_file_name"],
            as_attachment=False,
            conditional=True
        )

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/download-module-video/<int:resource_id>")
def download_module_video(resource_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_video_resources_table(cursor)

        cursor.execute("""
            SELECT original_file_name, stored_file_name
            FROM video_resources
            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "Video not found.", 404

        return send_from_directory(
            VIDEO_FOLDER,
            resource["stored_file_name"],
            as_attachment=True,
            download_name=resource["original_file_name"]
        )

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# CREATE ASSIGNMENT WITH MCQ QUESTIONS
# ==========================================

@app.route("/create-assignment", methods=["GET", "POST"])
def create_assignment():
    conn = None
    cursor = None
    message = ""

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_modules_table(cursor)
        create_assignment_resources_table(cursor)
        conn.commit()

        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            duration = request.form.get("duration", "").strip()
            course_format = request.form.get("course_format", "").strip()
            day_number = request.form.get("day_number", "").strip()
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            question_texts = request.form.getlist("question_text")

            if not all([
                course_name, duration, course_format,
                day_number, title
            ]):
                message = "Please fill all assignment details."

            elif duration not in DURATIONS or course_format not in FORMATS:
                message = "Please select a valid duration and format."

            elif not validate_assignment_day(duration, day_number):
                message = "Please enter a valid day number."

            elif not question_texts or not any(
                q.strip() for q in question_texts
            ):
                message = "Please add at least one question."

            else:
                cursor.execute("""
                    INSERT INTO assignments
                    (course_name, duration, course_format,
                     day_number, title, description)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    course_name, duration, course_format,
                    int(day_number), title, description
                ))

                assignment_id = cursor.lastrowid

                for index, question_text in enumerate(question_texts):
                    question_text = question_text.strip()

                    if not question_text:
                        continue

                    options = request.form.getlist(f"options_{index}")
                    correct_option = request.form.get(
                        f"correct_{index}", ""
                    )

                    if len(options) != 4 or not all(
                        o.strip() for o in options
                    ):
                        raise ValueError(
                            f"Question {index + 1}: enter all 4 options."
                        )

                    if correct_option not in ["0", "1", "2", "3"]:
                        raise ValueError(
                            f"Question {index + 1}: select the correct answer."
                        )

                    audio_file = request.files.get(
                        f"question_audio_{index}"
                    )
                    audio_name = save_audio_file(audio_file)

                    cursor.execute("""
                        INSERT INTO assignment_questions
                        (assignment_id, question_text, audio_file)
                        VALUES (%s, %s, %s)
                    """, (assignment_id, question_text, audio_name))

                    question_id = cursor.lastrowid

                    for option_index, option in enumerate(options):
                        cursor.execute("""
                            INSERT INTO question_options
                            (question_id, option_text, is_correct)
                            VALUES (%s, %s, %s)
                        """, (
                            question_id,
                            option.strip(),
                            option_index == int(correct_option)
                        ))

                conn.commit()
                return redirect(url_for("view_assignments"))

        courses = get_courses(cursor)

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Create Assignment</title>
            <style>
                body {
                    font-family: Arial;
                    margin: 30px;
                    background: #f5f6fa;
                }
                .container {
                    background: white;
                    padding: 25px;
                    max-width: 750px;
                    margin: auto;
                    border-radius: 10px;
                }
                input, select, textarea {
                    width: 100%;
                    padding: 10px;
                    margin: 8px 0 15px;
                    box-sizing: border-box;
                }
                .question {
                    border: 1px solid #ccc;
                    padding: 15px;
                    margin: 18px 0;
                    border-radius: 8px;
                }
                button {
                    padding: 12px 20px;
                    margin: 8px 4px;
                    cursor: pointer;
                    border: 0;
                    border-radius: 6px;
                    background: #6846a5;
                    color: white;
                }
                .message { color: green; }
            </style>
        </head>
        <body>
        <div class="container">
            <h2>Create MCQ Assignment</h2>
            <p class="message">{{ message }}</p>

            <form method="POST" enctype="multipart/form-data">
                <label>Course</label>
                <select name="course_name" required>
                    <option value="">Select Course</option>
                    {% for c in courses %}
                    <option value="{{ c.course_name }}">
                        {{ c.course_name }}
                    </option>
                    {% endfor %}
                </select>

                <label>Duration</label>
                <select name="duration" required>
                    {% for d in durations %}
                    <option value="{{ d }}">{{ d }}</option>
                    {% endfor %}
                </select>

                <label>Learning Format</label>
                <select name="course_format" required>
                    {% for f in formats %}
                    <option value="{{ f }}">{{ f }}</option>
                    {% endfor %}
                </select>

                <label>Day Number</label>
                <input type="number" name="day_number" min="1" required>

                <label>Assignment Title</label>
                <input type="text" name="title" required>

                <label>Description</label>
                <textarea name="description"></textarea>

                <hr>
                <h3>Questions</h3>
                <div id="questions"></div>

                <button type="button" onclick="addQuestion()">
                    + Add Question
                </button>

                <button type="submit">Create Assignment</button>
            </form>

            <p><a href="/upload-assignment-pdf">Upload Assignment PDF</a></p>
            <a href="/assignments">View Assignments</a><br><br>
            <a href="/">Back to Dashboard</a>
        </div>

        <script>
            let questionCount = 0;

            function addQuestion() {
                const index = questionCount++;
                const div = document.createElement("div");
                div.className = "question";

                div.innerHTML = `
                    <h3>Question ${index + 1}</h3>

                    <label>Question Text</label>
                    <textarea name="question_text" required></textarea>

                    <label>Option 1</label>
                    <input type="text" name="options_${index}" required>

                    <label>Option 2</label>
                    <input type="text" name="options_${index}" required>

                    <label>Option 3</label>
                    <input type="text" name="options_${index}" required>

                    <label>Option 4</label>
                    <input type="text" name="options_${index}" required>

                    <label>Correct Answer</label>
                    <select name="correct_${index}" required>
                        <option value="">Select Correct Option</option>
                        <option value="0">Option 1</option>
                        <option value="1">Option 2</option>
                        <option value="2">Option 3</option>
                        <option value="3">Option 4</option>
                    </select>

                    <label>Question Audio (Optional)</label>
                    <input type="file" name="question_audio_${index}"
                           accept=".mp3,.wav,.ogg,.m4a">
                `;

                document.getElementById("questions").appendChild(div);
            }

            addQuestion();
        </script>
        </body>
        </html>
        """, courses=courses, durations=DURATIONS,
             formats=FORMATS, message=message)

    except (mysql.connector.Error, ValueError, OSError) as err:
        if conn and conn.is_connected():
            conn.rollback()
        return f"Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# UPLOAD ASSIGNMENT PDF
# ==========================================

@app.route("/upload-assignment-pdf", methods=["GET", "POST"])
def upload_assignment_pdf():
    conn = None
    cursor = None
    message = ""

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_assignment_resources_table(cursor)
        conn.commit()

        if request.method == "POST":
            assignment_id = request.form.get("assignment_id", "").strip()
            pdf_file = request.files.get("pdf_file")

            if not assignment_id or not pdf_file or not pdf_file.filename:
                message = "Please select assignment and PDF."
            else:
                cursor.execute("""
                    SELECT assignment_id FROM assignments
                    WHERE assignment_id = %s
                """, (assignment_id,))
                assignment = cursor.fetchone()

                if not assignment:
                    message = "Assignment not found."
                else:
                    original_name, stored_name = save_pdf_file(
                        pdf_file, ASSIGNMENT_FOLDER
                    )

                    cursor.execute("""
                        INSERT INTO assignment_resources
                        (assignment_id, original_file_name, stored_file_name)
                        VALUES (%s, %s, %s)
                    """, (assignment_id, original_name, stored_name))

                    conn.commit()
                    message = "Assignment PDF Uploaded Successfully!"

        cursor.execute("""
            SELECT assignment_id, title, course_name, duration, day_number
            FROM assignments
            ORDER BY created_at DESC
        """)
        assignments = cursor.fetchall()

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Upload Assignment PDF</title>
            <style>
                body {
                    font-family: Arial;
                    background: #f4f4f9;
                    padding: 30px;
                }
                .container {
                    background: white;
                    padding: 25px;
                    max-width: 650px;
                    margin: auto;
                    border-radius: 12px;
                }
                label {
                    display: block;
                    margin-top: 18px;
                    font-weight: bold;
                }
                select, input {
                    width: 100%;
                    padding: 12px;
                    margin-top: 8px;
                    box-sizing: border-box;
                }
                button {
                    margin-top: 20px;
                    padding: 12px 25px;
                    background: #6846a5;
                    color: white;
                    border: 0;
                    border-radius: 6px;
                    cursor: pointer;
                }
                .success { color: green; }
            </style>
        </head>
        <body>
        <div class="container">
            <h2>Upload Assignment PDF</h2>
            <p class="success">{{ message }}</p>

            <form method="POST" enctype="multipart/form-data">
                <label>Select Assignment</label>
                <select name="assignment_id" required>
                    <option value="">Choose Assignment</option>
                    {% for a in assignments %}
                    <option value="{{ a.assignment_id }}">
                        {{ a.course_name }} - {{ a.title }} -
                        Day {{ a.day_number }}
                    </option>
                    {% endfor %}
                </select>

                <label>Select Assignment PDF</label>
                <input type="file" name="pdf_file"
                       accept=".pdf,application/pdf" required>

                <button type="submit">Upload Assignment PDF</button>
            </form>

            <p><a href="/assignments">View Assignments</a></p>
            <p><a href="/">Back to Dashboard</a></p>
        </div>
        </body>
        </html>
        """, assignments=assignments, message=message)

    except (mysql.connector.Error, OSError, ValueError) as err:
        if conn and conn.is_connected():
            conn.rollback()
        return f"Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# VIEW / DOWNLOAD ASSIGNMENT PDF
# ==========================================

@app.route("/assignment-pdf/<int:resource_id>")
def view_assignment_pdf(resource_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_assignment_resources_table(cursor)

        cursor.execute("""
            SELECT stored_file_name FROM assignment_resources
            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "Assignment PDF not found.", 404

        return send_from_directory(
            ASSIGNMENT_FOLDER,
            resource["stored_file_name"],
            as_attachment=False
        )

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/download-assignment-pdf/<int:resource_id>")
def download_assignment_pdf(resource_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_assignment_resources_table(cursor)

        cursor.execute("""
            SELECT original_file_name, stored_file_name
            FROM assignment_resources
            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "PDF not found.", 404

        return send_from_directory(
            ASSIGNMENT_FOLDER,
            resource["stored_file_name"],
            as_attachment=True,
            download_name=resource["original_file_name"]
        )

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# VIEW ASSIGNMENTS
# ==========================================

@app.route("/assignments")
def view_assignments():
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_assignment_resources_table(cursor)
        conn.commit()

        cursor.execute("""
            SELECT * FROM assignments
            ORDER BY created_at DESC
        """)
        assignments = cursor.fetchall()

        for assignment in assignments:
            cursor.execute("""
                SELECT resource_id, original_file_name
                FROM assignment_resources
                WHERE assignment_id = %s
                ORDER BY uploaded_at DESC
            """, (assignment["assignment_id"],))
            assignment["pdfs"] = cursor.fetchall()

            cursor.execute("""
                SELECT COUNT(*) AS question_count
                FROM assignment_questions
                WHERE assignment_id = %s
            """, (assignment["assignment_id"],))
            assignment["question_count"] = cursor.fetchone()["question_count"]

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Assignment Management - Arivu Nest</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">

            <style>
                * {
                    box-sizing: border-box;
                    font-family: Arial, sans-serif;
                }

                body {
                    margin: 0;
                    padding: 30px;
                    background: #f4f5fb;
                    color: #25233a;
                }

                .container {
                    max-width: 1100px;
                    margin: auto;
                }

                .header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    flex-wrap: wrap;
                    gap: 15px;
                    margin-bottom: 25px;
                }

                h1 {
                    margin: 0 0 8px;
                    color: #35205f;
                }

                .subtitle {
                    color: #777;
                    margin: 0;
                }

                .top-actions {
                    display: flex;
                    gap: 10px;
                    flex-wrap: wrap;
                }

                .btn {
                    display: inline-block;
                    padding: 11px 16px;
                    border-radius: 7px;
                    text-decoration: none;
                    border: none;
                    cursor: pointer;
                    font-size: 14px;
                    font-weight: bold;
                }

                .primary {
                    background: #6846a5;
                    color: white;
                }

                .secondary {
                    background: #e9e2f7;
                    color: #51328a;
                }

                .assignment {
                    background: white;
                    border-radius: 12px;
                    padding: 22px;
                    margin-bottom: 18px;
                    box-shadow: 0 3px 12px rgba(0,0,0,0.06);
                    border: 1px solid #ece9f3;
                }

                .assignment h2 {
                    margin: 0 0 12px;
                    color: #35205f;
                }

                .details {
                    display: flex;
                    flex-wrap: wrap;
                    gap: 10px;
                    margin: 14px 0;
                }

                .tag {
                    background: #f0ebfa;
                    color: #57378d;
                    padding: 7px 11px;
                    border-radius: 20px;
                    font-size: 13px;
                }

                .description {
                    color: #666;
                    line-height: 1.5;
                }

                .actions {
                    display: flex;
                    flex-wrap: wrap;
                    gap: 9px;
                    margin-top: 18px;
                }

                .view {
                    background: #6846a5;
                    color: white;
                }

                .edit {
                    background: #e8f1ff;
                    color: #245b9d;
                }

                .delete {
                    background: #ffe9e9;
                    color: #b52d2d;
                }

                .pdf-box {
                    background: #f8f6fc;
                    border-radius: 8px;
                    padding: 12px;
                    margin-top: 12px;
                }

                .pdf-box a {
                    color: #6846a5;
                    margin-right: 14px;
                    text-decoration: none;
                    font-weight: bold;
                }

                .empty {
                    text-align: center;
                    background: white;
                    padding: 50px 20px;
                    border-radius: 12px;
                }

                .empty h2 {
                    color: #6846a5;
                }

                form { display: inline; }

                @media(max-width:600px) {
                    body { padding: 15px; }
                    .header { align-items: flex-start; }
                    .btn { font-size: 12px; }
                }
            </style>
        </head>

        <body>
        <div class="container">

            <div class="header">
                <div>
                    <h1>Assignment Management</h1>
                    <p class="subtitle">
                        Create, view and manage course assignments.
                    </p>
                </div>

                <div class="top-actions">
                    <a class="btn primary" href="/create-assignment">
                        + Create Assignment
                    </a>

                    <a class="btn secondary" href="/upload-assignment-pdf">
                        Upload PDF
                    </a>
                </div>
            </div>

            {% for a in assignments %}
            <div class="assignment">

                <h2>{{ a.title }}</h2>

                <div class="details">
                    <span class="tag">{{ a.course_name }}</span>
                    <span class="tag">{{ a.duration }}</span>
                    <span class="tag">{{ a.course_format }}</span>
                    <span class="tag">Day {{ a.day_number }}</span>
                    <span class="tag">{{ a.question_count }} Questions</span>
                </div>

                <p class="description">
                    {{ a.description or "No description added." }}
                </p>

                <div class="actions">
                    <a class="btn view"
                       href="/assignment/{{ a.assignment_id }}">
                       View Questions
                    </a>

                    <a class="btn edit"
                       href="/edit-assignment/{{ a.assignment_id }}">
                       Edit Assignment
                    </a>

                    <form method="POST"
                          action="/delete-assignment/{{ a.assignment_id }}"
                          onsubmit="return confirm('Are you sure you want to delete this assignment?');">
                        <button class="btn delete" type="submit">
                            Delete Assignment
                        </button>
                    </form>
                </div>

                {% if a.pdfs %}
                    <div class="pdf-box">
                        <strong>Assignment PDF Files</strong>

                        {% for pdf in a.pdfs %}
                        <p>
                            {{ pdf.original_file_name }}

                            <a href="/assignment-pdf/{{ pdf.resource_id }}"
                               target="_blank">View PDF</a>

                            <a href="/download-assignment-pdf/{{ pdf.resource_id }}">
                               Download PDF
                            </a>
                        </p>
                        {% endfor %}
                    </div>
                {% else %}
                    <p class="description">
                        No PDF uploaded for this assignment.
                    </p>
                {% endif %}

            </div>
            {% else %}
            <div class="empty">
                <h2>No Assignments Created Yet</h2>
                <p>Create your first MCQ assignment to display it here.</p>
                <a class="btn primary" href="/create-assignment">
                    Create First Assignment
                </a>
            </div>
            {% endfor %}

            <br>
            <a class="btn secondary" href="/">Back to Dashboard</a>

        </div>
        </body>
        </html>
        """, assignments=assignments)

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# EDIT ASSIGNMENT
# ==========================================

@app.route("/edit-assignment/<int:assignment_id>", methods=["GET", "POST"])
def edit_assignment(assignment_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_assignment_resources_table(cursor)
        conn.commit()

        cursor.execute("""
            SELECT * FROM assignments
            WHERE assignment_id = %s
        """, (assignment_id,))
        assignment = cursor.fetchone()

        if not assignment:
            return "Assignment not found.", 404

        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            duration = request.form.get("duration", "").strip()
            course_format = request.form.get("course_format", "").strip()
            day_number = request.form.get("day_number", "").strip()
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()

            if not all([
                course_name, duration, course_format,
                day_number, title
            ]):
                return "Please fill all required fields."

            if duration not in DURATIONS or course_format not in FORMATS:
                return "Invalid duration or learning format."

            if not validate_assignment_day(duration, day_number):
                return "Please enter a valid day number."

            cursor.execute("""
                UPDATE assignments
                SET course_name = %s,
                    duration = %s,
                    course_format = %s,
                    day_number = %s,
                    title = %s,
                    description = %s
                WHERE assignment_id = %s
            """, (
                course_name,
                duration,
                course_format,
                int(day_number),
                title,
                description,
                assignment_id
            ))

            conn.commit()
            return redirect(url_for("view_assignments"))

        courses = get_courses(cursor)

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Edit Assignment</title>
            <style>
                body {
                    font-family: Arial;
                    background: #f4f5fb;
                    padding: 30px;
                }
                .container {
                    background: white;
                    padding: 25px;
                    max-width: 700px;
                    margin: auto;
                    border-radius: 12px;
                }
                label {
                    display: block;
                    margin-top: 15px;
                    font-weight: bold;
                }
                input, select, textarea {
                    width: 100%;
                    padding: 12px;
                    margin-top: 7px;
                    box-sizing: border-box;
                }
                button {
                    margin-top: 20px;
                    padding: 12px 20px;
                    background: #6846a5;
                    color: white;
                    border: 0;
                    border-radius: 6px;
                    cursor: pointer;
                }
                a { color: #6846a5; }
            </style>
        </head>
        <body>
        <div class="container">
            <h2>Edit Assignment</h2>

            <form method="POST">

                <label>Course</label>
                <select name="course_name" required>
                    {% for c in courses %}
                    <option value="{{ c.course_name }}"
                        {% if c.course_name == assignment.course_name %}
                        selected
                        {% endif %}>
                        {{ c.course_name }}
                    </option>
                    {% endfor %}
                </select>

                <label>Duration</label>
                <select name="duration" required>
                    {% for d in durations %}
                    <option value="{{ d }}"
                        {% if d == assignment.duration %}
                        selected
                        {% endif %}>
                        {{ d }}
                    </option>
                    {% endfor %}
                </select>

                <label>Learning Format</label>
                <select name="course_format" required>
                    {% for f in formats %}
                    <option value="{{ f }}"
                        {% if f == assignment.course_format %}
                        selected
                        {% endif %}>
                        {{ f }}
                    </option>
                    {% endfor %}
                </select>

                <label>Day Number</label>
                <input type="number" name="day_number"
                       min="1" max="120"
                       value="{{ assignment.day_number }}" required>

                <label>Assignment Title</label>
                <input type="text" name="title"
                       value="{{ assignment.title }}" required>

                <label>Description</label>
                <textarea name="description">{{ assignment.description or "" }}</textarea>

                <button type="submit">Save Changes</button>
            </form>

            <p><a href="/assignments">Cancel and Go Back</a></p>
        </div>
        </body>
        </html>
        """, assignment=assignment, courses=courses,
             durations=DURATIONS, formats=FORMATS)

    except mysql.connector.Error as err:
        if conn and conn.is_connected():
            conn.rollback()
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# DELETE ASSIGNMENT
# ==========================================

@app.route("/delete-assignment/<int:assignment_id>", methods=["POST"])
def delete_assignment(assignment_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_assignment_resources_table(cursor)
        conn.commit()

        cursor.execute("""
            SELECT audio_file
            FROM assignment_questions
            WHERE assignment_id = %s
        """, (assignment_id,))
        audio_files = cursor.fetchall()

        cursor.execute("""
            SELECT stored_file_name
            FROM assignment_resources
            WHERE assignment_id = %s
        """, (assignment_id,))
        pdf_files = cursor.fetchall()

        cursor.execute("""
            SELECT question_id
            FROM assignment_questions
            WHERE assignment_id = %s
        """, (assignment_id,))
        question_ids = [
            row["question_id"] for row in cursor.fetchall()
        ]

        for question_id in question_ids:
            cursor.execute("""
                DELETE FROM question_options
                WHERE question_id = %s
            """, (question_id,))

        cursor.execute("""
            DELETE FROM assignment_questions
            WHERE assignment_id = %s
        """, (assignment_id,))

        cursor.execute("""
            DELETE FROM assignment_resources
            WHERE assignment_id = %s
        """, (assignment_id,))

        cursor.execute("""
            DELETE FROM assignments
            WHERE assignment_id = %s
        """, (assignment_id,))

        conn.commit()

        for audio in audio_files:
            delete_stored_file(AUDIO_FOLDER, audio["audio_file"])

        for pdf in pdf_files:
            delete_stored_file(
                ASSIGNMENT_FOLDER, pdf["stored_file_name"]
            )

        return redirect(url_for("view_assignments"))

    except mysql.connector.Error as err:
        if conn and conn.is_connected():
            conn.rollback()
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# VIEW ASSIGNMENT QUESTIONS
# ==========================================

@app.route("/assignment/<int:assignment_id>")
def view_assignment_questions(assignment_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection_initialized()
        cursor = conn.cursor(dictionary=True)

        create_assignment_resources_table(cursor)
        conn.commit()

        cursor.execute("""
            SELECT * FROM assignments
            WHERE assignment_id = %s
        """, (assignment_id,))
        assignment = cursor.fetchone()

        if not assignment:
            return "Assignment not found.", 404

        cursor.execute("""
            SELECT * FROM assignment_questions
            WHERE assignment_id = %s
            ORDER BY question_id
        """, (assignment_id,))
        questions = cursor.fetchall()

        for question in questions:
            cursor.execute("""
                SELECT option_id, option_text
                FROM question_options
                WHERE question_id = %s
                ORDER BY option_id
            """, (question["question_id"],))
            question["options"] = cursor.fetchall()

        cursor.execute("""
            SELECT resource_id, original_file_name
            FROM assignment_resources
            WHERE assignment_id = %s
        """, (assignment_id,))
        assignment_pdfs = cursor.fetchall()

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{{ assignment.title }}</title>
            <style>
                body {
                    font-family: Arial;
                    margin: 30px;
                    background: #f4f4f9;
                }
                .container {
                    max-width: 850px;
                    margin: auto;
                }
                .question {
                    background: white;
                    border: 1px solid #ddd;
                    padding: 18px;
                    margin: 15px 0;
                    border-radius: 8px;
                }
                .option {
                    padding: 8px;
                    margin: 5px 0;
                    background: #f6f3fb;
                    border-radius: 5px;
                }
                a { color: #6846a5; }
            </style>
        </head>
        <body>
        <div class="container">

            <h2>{{ assignment.title }}</h2>

            <p><strong>Course:</strong> {{ assignment.course_name }}</p>
            <p><strong>Duration:</strong> {{ assignment.duration }}</p>
            <p><strong>Format:</strong> {{ assignment.course_format }}</p>
            <p><strong>Day:</strong> {{ assignment.day_number }}</p>
            <p>{{ assignment.description }}</p>

            <hr>

            <h3>Assignment PDF</h3>

            {% for pdf in assignment_pdfs %}
            <p>
                {{ pdf.original_file_name }}
                <a href="/assignment-pdf/{{ pdf.resource_id }}"
                   target="_blank">View PDF</a>
                |
                <a href="/download-assignment-pdf/{{ pdf.resource_id }}">
                    Download PDF
                </a>
            </p>
            {% else %}
            <p>No PDF uploaded.</p>
            {% endfor %}

            <hr>

            <h3>Questions</h3>

            {% for q in questions %}
            <div class="question">
                <h3>{{ loop.index }}. {{ q.question_text }}</h3>

                {% if q.audio_file %}
                <audio controls>
                    <source src="{{ url_for(
                        'static',
                        filename='uploads/audio/' + q.audio_file
                    ) }}">
                </audio>
                {% endif %}

                {% for option in q.options %}
                <div class="option">
                    {{ loop.index }}. {{ option.option_text }}
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p>No questions added.</p>
            {% endfor %}

            <br>
            <a href="/assignments">Back to Assignments</a>

        </div>
        </body>
        </html>
        """, assignment=assignment, questions=questions,
             assignment_pdfs=assignment_pdfs)

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(413)
def file_too_large(error):
    return "File is too large. Maximum upload size is 250 MB.", 413


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/health")
def health_check():
    return "Arivu Nest LMS is running successfully!"


# ==========================================
# RUN APPLICATION - RENDER COMPATIBILITY
# ==========================================

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
