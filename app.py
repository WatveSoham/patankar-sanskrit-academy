import os
import csv
import io
import sqlite3
import psycopg2

from psycopg2.extras import RealDictCursor

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    flash,
    session,
    Response
)

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "temporary-local-key"
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=True
)

# PostgreSQL database URL from Render Environment
DATABASE_URL = os.environ.get("DATABASE_URL")

# Old SQLite database path (used only for migration if available)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_DATABASE = os.path.join(BASE_DIR, "database.db")


# PostgreSQL connection
def get_db_connection():

    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured.")

    database_url = DATABASE_URL

    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql://",
            1
        )

    return psycopg2.connect(
        database_url,
        cursor_factory=RealDictCursor
    )


# Create PostgreSQL table
def init_db():

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS admission_applications (

                    id SERIAL PRIMARY KEY,

                    full_name TEXT NOT NULL,

                    school_name TEXT NOT NULL,

                    board TEXT NOT NULL,

                    standard TEXT NOT NULL,

                    contact_number TEXT NOT NULL,

                    email TEXT NOT NULL,

                    message TEXT,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                )
            """)

        conn.commit()

    finally:
        conn.close()


# Import old SQLite records if database.db is available
def migrate_sqlite_data():

    if not os.path.exists(SQLITE_DATABASE):
        print("No old SQLite database found. Skipping migration.")
        return

    sqlite_conn = sqlite3.connect(SQLITE_DATABASE)
    sqlite_conn.row_factory = sqlite3.Row

    postgres_conn = get_db_connection()

    try:

        old_records = sqlite_conn.execute("""
            SELECT * FROM admission_applications
        """).fetchall()

        with postgres_conn.cursor() as cur:

            for row in old_records:

                cur.execute("""
                    INSERT INTO admission_applications
                    (
                        id,
                        full_name,
                        school_name,
                        board,
                        standard,
                        contact_number,
                        email,
                        message,
                        created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)

                    ON CONFLICT (id) DO NOTHING
                """, (
                    row["id"],
                    row["full_name"],
                    row["school_name"],
                    row["board"],
                    row["standard"],
                    row["contact_number"],
                    row["email"],
                    row["message"],
                    row["created_at"]
                ))

            cur.execute("""
                SELECT setval(
                    pg_get_serial_sequence(
                        'admission_applications',
                        'id'
                    ),
                    COALESCE(
                        (SELECT MAX(id) FROM admission_applications),
                        1
                    ),
                    EXISTS (
                        SELECT 1 FROM admission_applications
                    )
                )
            """)

        postgres_conn.commit()

        print(
            f"SQLite migration completed. "
            f"{len(old_records)} old records checked."
        )

    finally:
        sqlite_conn.close()
        postgres_conn.close()


# Initialize database
init_db()
migrate_sqlite_data()


# Homepage
@app.route("/")
def index():
    return render_template("index.html")


# About page
@app.route("/about")
def about():
    return render_template("about.html")


# Courses page
@app.route("/courses")
def courses():
    return render_template("courses.html")


# Gallery page
@app.route("/gallery")
def gallery():
    return render_template("gallery.html")


# Contact page
@app.route("/contact")
def contact():
    return render_template("contact.html")


# Admission form submission
@app.route("/submit-admission", methods=["POST"])
def submit_admission():

    full_name = request.form.get("full_name", "").strip()
    school_name = request.form.get("school_name", "").strip()
    board = request.form.get("board", "").strip()
    standard = request.form.get("standard", "").strip()
    contact_number = request.form.get("contact_number", "").strip()
    email = request.form.get("email", "").strip()
    message = request.form.get("message", "").strip()

    if not all([
        full_name,
        school_name,
        board,
        standard,
        contact_number,
        email
    ]):

        flash("कृपया सर्व आवश्यक माहिती भरा.")
        return redirect("/contact")

    if board not in ["SSC", "CBSE"]:

        flash("कृपया योग्य बोर्ड निवडा.")
        return redirect("/contact")

    if standard not in [
        "6 वी", "7 वी", "8 वी", "9 वी", "10 वी"
    ]:

        flash("कृपया योग्य इयत्ता निवडा.")
        return redirect("/contact")

    if not contact_number.isdigit() or len(contact_number) != 10:

        flash("कृपया योग्य 10 अंकी मोबाईल क्रमांक भरा.")
        return redirect("/contact")

    conn = get_db_connection()

    try:

        with conn.cursor() as cur:

            cur.execute("""
                INSERT INTO admission_applications
                (
                    full_name,
                    school_name,
                    board,
                    standard,
                    contact_number,
                    email,
                    message
                )

                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                full_name,
                school_name,
                board,
                standard,
                contact_number,
                email,
                message
            ))

        conn.commit()

    except Exception:

        conn.rollback()
        app.logger.exception("Admission submission failed.")

        flash("अर्ज जमा करताना काही त्रुटी आली. कृपया पुन्हा प्रयत्न करा.")
        return redirect("/contact")

    finally:
        conn.close()

    flash("आपला प्रवेश अर्ज यशस्वीरित्या जमा झाला आहे!")

    return redirect("/contact")


# Admin login
@app.route("/admin", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        password = request.form.get("password", "")
        admin_password = os.environ.get("ADMIN_PASSWORD")

        if admin_password and password == admin_password:

            session["admin_logged_in"] = True

            return redirect("/admin/dashboard")

        flash("चुकीचा पासवर्ड!")

    return render_template("admin_login.html")


# Admin dashboard
@app.route("/admin/dashboard")
def admin_dashboard():

    if not session.get("admin_logged_in"):
        return redirect("/admin")

    conn = get_db_connection()

    try:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT * FROM admission_applications
                ORDER BY id DESC
            """)

            applications = cur.fetchall()

    finally:
        conn.close()

    return render_template(
        "admin_dashboard.html",
        applications=applications
    )


# Download admission records
@app.route("/admin/download")
def admin_download():

    if not session.get("admin_logged_in"):
        return redirect("/admin")

    conn = get_db_connection()

    try:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT * FROM admission_applications
                ORDER BY id DESC
            """)

            applications = cur.fetchall()

    finally:
        conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "ID",
        "Full Name",
        "School",
        "Board",
        "Standard",
        "Contact",
        "Email",
        "Message",
        "Date"
    ])

    for row in applications:

        writer.writerow([
            row["id"],
            row["full_name"],
            row["school_name"],
            row["board"],
            row["standard"],
            row["contact_number"],
            row["email"],
            row["message"],
            row["created_at"]
        ])

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=admission_records.csv"
        }
    )


# Admin logout
@app.route("/admin/logout")
def admin_logout():

    session.pop("admin_logged_in", None)

    return redirect("/admin")


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
