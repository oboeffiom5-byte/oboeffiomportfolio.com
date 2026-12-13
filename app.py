from flask import Flask, render_template, request, session, redirect, Response
import os
import json
import uuid
import psycopg2
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# ------------------------------------------------------------
# CREATE TABLES
# ------------------------------------------------------------
def create_tables(connection):
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS people (
            id SERIAL PRIMARY KEY,
            username VARCHAR(100),
            email VARCHAR(150) UNIQUE,
            password TEXT,
            role VARCHAR(20) DEFAULT 'user',
            status VARCHAR(20) DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            profile_image TEXT
        )
    """)

    cursor.execute("ALTER TABLE people ADD COLUMN IF NOT EXISTS profile_image TEXT")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_activities (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES people(id),
            action TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS site_visits (
            id SERIAL PRIMARY KEY,
            visitor_id VARCHAR(100),
            page VARCHAR(200),
            visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    cursor.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ------------------------------------------------------------
# GOOGLE SEO: SITEMAP
# ------------------------------------------------------------
@app.route("/sitemap.xml")
def sitemap():
    website_url = "https://oboeffiomportfolio-com.vercel.app"

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url>
        <loc>{website_url}/</loc>
    </url>
    <url>
        <loc>{website_url}/about</loc>
    </url>
    <url>
        <loc>{website_url}/work</loc>
    </url>
    <url>
        <loc>{website_url}/contact</loc>
    </url>
</urlset>
"""

    return Response(xml, mimetype="application/xml")


# ------------------------------------------------------------
# GOOGLE SEO: ROBOTS.TXT
# ------------------------------------------------------------
@app.route("/robots.txt")
def robots():
    content = """User-agent: *
Allow: /

Sitemap: https://oboeffiomportfolio-com.vercel.app/sitemap.xml
"""

    return Response(content, mimetype="text/plain")


# ------------------------------------------------------------
# PORTFOLIO PAGES
# ------------------------------------------------------------
@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/work")
def work():
    return render_template("work.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


# ------------------------------------------------------------
# HOME
# ------------------------------------------------------------
@app.route("/")
def home():
    try:
        connection = psycopg2.connect(
            os.getenv("DATABASE_URL"),
            sslmode=os.getenv("DB_SSLMODE", "prefer")
        )

        create_tables(connection)

        cursor = connection.cursor()

        if "visitor_id" not in session:
            session["visitor_id"] = str(uuid.uuid4())

        cursor.execute(
            "INSERT INTO site_visits (visitor_id, page) VALUES (%s, %s)",
            (session["visitor_id"], "/")
        )

        connection.commit()
        cursor.close()
        connection.close()

    except Exception:
        pass

    return render_template("index.html")


# ------------------------------------------------------------
# HEALTH CHECK
# ------------------------------------------------------------
@app.route("/health")
def health():
    return {"status": "ok"}, 200


# ------------------------------------------------------------
# SIGNUP
# ------------------------------------------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    message = None
    message_type = "error"

    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        try:
            connection = psycopg2.connect(
                os.getenv("DATABASE_URL"),
                sslmode=os.getenv("DB_SSLMODE", "prefer")
            )

            create_tables(connection)

            cursor = connection.cursor()

            cursor.execute(
                "SELECT id FROM people WHERE email = %s",
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                message = "An account with this email already exists."

            elif len(password) < 8:
                message = "Your password must contain at least 8 characters."

            else:
                hashed_password = generate_password_hash(password)

                cursor.execute(
                    """
                    INSERT INTO people (username, email, password)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (username, email, hashed_password)
                )

                new_user = cursor.fetchone()

                cursor.execute(
                    """
                    INSERT INTO user_activities (user_id, action)
                    VALUES (%s, %s)
                    """,
                    (new_user[0], "Created an account")
                )

                connection.commit()

                message = "Your account has been created. You can now log in."
                message_type = "success"

            cursor.close()
            connection.close()

        except Exception:
            message = "We couldn't connect to the database. Check your DATABASE_URL and try again."

    return render_template(
        "signup.html",
        message=message,
        message_type=message_type
    )


# ------------------------------------------------------------
# USER LOGIN
# ------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    message = None

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        try:
            connection = psycopg2.connect(
                os.getenv("DATABASE_URL"),
                sslmode=os.getenv("DB_SSLMODE", "prefer")
            )

            create_tables(connection)

            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT id, username, email, password, role, status, profile_image
                FROM people
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user is None:
                message = "We couldn't find an account with that email."

            elif not check_password_hash(user[3], password):
                message = "The password you entered is incorrect."

            elif user[5] != "active":
                message = "This account is inactive. Please contact an administrator."

            else:
                session.clear()

                session["user_id"] = user[0]
                session["username"] = user[1]
                session["role"] = user[4]
                session["profile_image"] = user[6]

                cursor.execute(
                    """
                    INSERT INTO user_activities (user_id, action)
                    VALUES (%s, %s)
                    """,
                    (user[0], "Logged in")
                )

                connection.commit()
                cursor.close()
                connection.close()

                if user[4] == "admin":
                    return redirect("/admin/dashboard")

                return redirect("/dashboard")

            cursor.close()
            connection.close()

        except Exception:
            message = "We couldn't connect to the database. Check your DATABASE_URL and try again."

    return render_template(
        "login.html",
        message=message,
        message_type="error"
    )


# ------------------------------------------------------------
# USER DASHBOARD
# ------------------------------------------------------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") == "admin":
        return redirect("/admin/dashboard")

    try:
        connection = psycopg2.connect(
            os.getenv("DATABASE_URL"),
            sslmode=os.getenv("DB_SSLMODE", "prefer")
        )

        cursor = connection.cursor()

        cursor.execute(
            "SELECT profile_image FROM people WHERE id = %s",
            (session["user_id"],)
        )

        result = cursor.fetchone()

        profile_image = result[0] if result else None

        cursor.close()
        connection.close()

    except Exception:
        profile_image = session.get("profile_image")

    return render_template(
        "dashboard.html",
        username=session["username"],
        profile_image=profile_image
    )


# ------------------------------------------------------------
# PROFILE PAGE
# ------------------------------------------------------------
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        return redirect("/login")

    message = None
    message_type = "success"

    try:
        connection = psycopg2.connect(
            os.getenv("DATABASE_URL"),
            sslmode=os.getenv("DB_SSLMODE", "prefer")
        )

        create_tables(connection)

        cursor = connection.cursor()

        if request.method == "POST":
            username = request.form["username"].strip()
            email = request.form["email"].strip().lower()

            cursor.execute(
                "SELECT id FROM people WHERE email = %s AND id != %s",
                (email, session["user_id"])
            )

            existing_email = cursor.fetchone()

            if existing_email:
                message = "That email address is already in use."
                message_type = "error"

            elif not username or not email:
                message = "Name and email are required."
                message_type = "error"

            else:
                cursor.execute(
                    """
                    UPDATE people
                    SET username = %s, email = %s
                    WHERE id = %s
                    """,
                    (username, email, session["user_id"])
                )

                session["username"] = username

                message = "Your profile details have been updated."

            photo = request.files.get("profile_image")

            if photo and photo.filename:
                if allowed_file(photo.filename):
                    filename = secure_filename(
                        str(session["user_id"]) + "_" + photo.filename
                    )

                    photo.save(os.path.join(UPLOAD_FOLDER, filename))

                    cursor.execute(
                        "UPDATE people SET profile_image = %s WHERE id = %s",
                        ("uploads/" + filename, session["user_id"])
                    )

                    session["profile_image"] = "uploads/" + filename

                    message = "Your profile has been updated."
                    message_type = "success"

                else:
                    message = "Please upload a PNG, JPG, JPEG or WEBP image."
                    message_type = "error"

            connection.commit()

        cursor.execute(
            """
            SELECT username, email, profile_image
            FROM people
            WHERE id = %s
            """,
            (session["user_id"],)
        )

        person = cursor.fetchone()

        cursor.close()
        connection.close()

    except Exception:
        person = (
            session.get("username"),
            "",
            session.get("profile_image")
        )

        message = "We couldn't load your profile. Check your database connection."
        message_type = "error"

    return render_template(
        "profile.html",
        person=person,
        message=message,
        message_type=message_type
    )


# ------------------------------------------------------------
# ACCOUNT SETTINGS / CHANGE PASSWORD
# ------------------------------------------------------------
@app.route("/settings", methods=["GET", "POST"])
def settings():
    if "user_id" not in session:
        return redirect("/login")

    message = None
    message_type = "success"

    if request.method == "POST":
        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        try:
            connection = psycopg2.connect(
                os.getenv("DATABASE_URL"),
                sslmode=os.getenv("DB_SSLMODE", "prefer")
            )

            cursor = connection.cursor()

            cursor.execute(
                "SELECT password FROM people WHERE id = %s",
                (session["user_id"],)
            )

            stored_password = cursor.fetchone()

            if not stored_password or not check_password_hash(
                stored_password[0], current_password
            ):
                message = "Your current password is incorrect."
                message_type = "error"

            elif len(new_password) < 8:
                message = "Your new password must contain at least 8 characters."
                message_type = "error"

            elif new_password != confirm_password:
                message = "The new passwords do not match."
                message_type = "error"

            else:
                cursor.execute(
                    """
                    UPDATE people
                    SET password = %s
                    WHERE id = %s
                    """,
                    (
                        generate_password_hash(new_password),
                        session["user_id"]
                    )
                )

                cursor.execute(
                    """
                    INSERT INTO user_activities (user_id, action)
                    VALUES (%s, %s)
                    """,
                    (
                        session["user_id"],
                        "Changed account password"
                    )
                )

                connection.commit()

                message = "Your password has been changed successfully."

            cursor.close()
            connection.close()

        except Exception:
            message = "We couldn't update your password. Please try again."
            message_type = "error"

    return render_template(
        "settings.html",
        message=message,
        message_type=message_type
    )


# ------------------------------------------------------------
# ADMIN LOGIN
# ------------------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    message = None

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        try:
            connection = psycopg2.connect(
                os.getenv("DATABASE_URL"),
                sslmode=os.getenv("DB_SSLMODE", "prefer")
            )

            create_tables(connection)

            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT id, username, email, password, role, status, profile_image
                FROM people
                WHERE email = %s AND role = 'admin'
                """,
                (email,)
            )

            admin = cursor.fetchone()

            if admin is None:
                message = "No administrator account was found with that email."

            elif not check_password_hash(admin[3], password):
                message = "The password you entered is incorrect."

            elif admin[5] != "active":
                message = "This administrator account is inactive."

            else:
                session.clear()

                session["user_id"] = admin[0]
                session["username"] = admin[1]
                session["role"] = admin[4]
                session["profile_image"] = admin[6]

                cursor.execute(
                    """
                    INSERT INTO user_activities (user_id, action)
                    VALUES (%s, %s)
                    """,
                    (admin[0], "Administrator logged in")
                )

                connection.commit()
                cursor.close()
                connection.close()

                return redirect("/admin/dashboard")

            cursor.close()
            connection.close()

        except Exception:
            message = "We couldn't connect to the database. Check your DATABASE_URL and try again."

    return render_template(
        "admin_login.html",
        message=message,
        message_type="error"
    )


# ------------------------------------------------------------
# ADMIN DASHBOARD AND ANALYTICS
# ------------------------------------------------------------
@app.route("/admin/dashboard")
def admin_dashboard():
    if "user_id" not in session or session.get("role") != "admin":
        return redirect("/admin/login")

    try:
        connection = psycopg2.connect(
            os.getenv("DATABASE_URL"),
            sslmode=os.getenv("DB_SSLMODE", "prefer")
        )

        create_tables(connection)

        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM people")
        total_users = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM people WHERE role = 'admin'")
        total_admins = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM people WHERE status = 'active'")
        active_users = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM people WHERE status = 'inactive'")
        inactive_users = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT id, username, email, role, status, created_at, profile_image
            FROM people
            ORDER BY id DESC
            """
        )

        users = cursor.fetchall()

        cursor.execute("""
            SELECT people.username, user_activities.action, user_activities.created_at
            FROM user_activities
            JOIN people ON user_activities.user_id = people.id
            ORDER BY user_activities.id DESC
            LIMIT 12
        """)

        activities = cursor.fetchall()

        cursor.execute("""
            SELECT TO_CHAR(day_list.day, 'Dy') AS day_name,
                   COUNT(site_visits.id)
            FROM generate_series(
                CURRENT_DATE - INTERVAL '6 days',
                CURRENT_DATE,
                INTERVAL '1 day'
            ) AS day_list(day)
            LEFT JOIN site_visits
                ON DATE(site_visits.visited_at) = DATE(day_list.day)
            GROUP BY day_list.day
