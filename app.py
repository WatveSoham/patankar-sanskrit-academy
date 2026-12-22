from flask import Flask, render_template, request, redirect, flash
import sqlite3
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "temporary-local-key")

# Database connection
def get_db_connection():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    return conn

def init_db():
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS admission_applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    conn.close()


init_db()

# Create database table
def create_table():

    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS admission_applications (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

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

    conn.close()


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

    conn.execute("""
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

        VALUES (?, ?, ?, ?, ?, ?, ?)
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

    conn.close()

    flash("आपला प्रवेश अर्ज यशस्वीरित्या जमा झाला आहे!")

    return redirect("/contact")


if __name__ == "__main__":

    create_table()

    app.run(debug=True)
