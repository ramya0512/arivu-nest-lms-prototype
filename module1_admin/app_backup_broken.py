    return render_template("add_student.html")


# ==========================================
# DAYS / MODULES CREATION
# ==========================================

@app.route("/manage-modules", methods=["GET", "POST"])
def manage_modules():
    conn = None
    cursor = None
    message = ""

    try:
        conn = get_db_connection()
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

            elif duration not in DURATIONS or course_format not in FORMATS:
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
# ==========================================

@app.route("/upload-module-video", methods=["GET", "POST"])
def upload_module_video():
    conn = None
    cursor = None
    message = ""

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        create_video_resources_table(cursor)
        conn.commit()

        if request.method == "POST":
            module_id = request.form.get("module_id", "").strip()
            video_url = request.form.get("video_url", "").strip()

            if not module_id or not video_url:
                message = "Please select a module and enter the video URL."
            else:
                parsed_url = urlparse(video_url)
                if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
                    message = "Please enter a valid video URL starting with http:// or https://."
                else:
                    cursor.execute("""
                        SELECT module_id FROM course_modules
                        WHERE module_id = %s
                    """, (module_id,))
                    module = cursor.fetchone()

                    if not module:
                        message = "Selected module was not found."
                    else:
                        cursor.execute("""
                            INSERT INTO video_resources (module_id, video_url)
                            VALUES (%s, %s)
                        """, (module_id, video_url))
                        conn.commit()
                        return redirect(url_for("view_study_materials"))

        modules = get_module_choices(cursor)

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Add Module Video URL</title>
            <style>
                body {font-family:Arial;background:#f4f4f9;padding:30px}
                .container {background:white;padding:25px;max-width:650px;margin:auto;border-radius:12px}
                label {display:block;margin-top:16px;font-weight:bold}
                input,select,button {display:block;margin:12px 0;padding:12px;width:100%;box-sizing:border-box}
                button {background:#6846a5;color:white;border:0;border-radius:6px;cursor:pointer}
                .message {color:#b52d2d}
                .hint {color:#666;font-size:13px}
            </style>
        </head>
        <body>
        <div class="container">
            <h2>Add Module Video URL</h2>
            <p class="message">{{ message }}</p>
            <form method="POST">
                <label>Select Module</label>
                <select name="module_id" required>
                    <option value="">Choose Module</option>
                    {% for m in modules %}
                    <option value="{{ m.module_id }}">
                        {{ m.course_name }} - {{ m.duration }} -
                        {{ m.course_format }} - Day {{ m.day_number }} -
                        {{ m.module_name }}
                    </option>
                    {% endfor %}
                </select>

                <label>Video URL</label>
                <input type="url" name="video_url"
                       placeholder="Paste YouTube or other video URL"
                       required>
                <p class="hint">Paste a complete link starting with https://</p>
                <button type="submit">Save Video URL</button>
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

            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "Video not found.", 404

        # New records open the saved external video URL.
        if resource["video_url"]:
            return redirect(resource["video_url"])

        # Backward compatibility for videos uploaded before URL-only mode.
        if resource["stored_file_name"]:
            return send_from_directory(
                VIDEO_FOLDER,
                resource["stored_file_name"],
                as_attachment=False,
                conditional=True
            )

        return "Video URL not found.", 404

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
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        create_video_resources_table(cursor)

        cursor.execute("""
            SELECT video_url, original_file_name, stored_file_name
            FROM video_resources
            WHERE resource_id = %s
        """, (resource_id,))
        resource = cursor.fetchone()

        if not resource:
            return "Video not found.", 404

        if resource["video_url"]:
            return redirect(resource["video_url"])

        if resource["stored_file_name"]:
            return send_from_directory(
                VIDEO_FOLDER,
                resource["stored_file_name"],
                as_attachment=True,
                download_name=resource["original_file_name"] or "video"
            )

        return "Video URL not found.", 404

    except mysql.connector.Error as err:
        return f"Database Error: {err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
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
# VIEW ASSIGNMENTS - ASSIGNMENT MANAGEMENT
# ==========================================

@app.route("/assignments")
def view_assignments():
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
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
                    <source src="{{ url_for('static', filename='uploads/audio/' + q.audio_file) }}">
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
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )