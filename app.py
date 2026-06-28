from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image
from pyzbar.pyzbar import decode
import qrcode
import json
import os
import uuid

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

USER_FILE = "users.json"
UPLOAD_FOLDER = "uploads"
QR_FOLDER = "static/generated"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(QR_FOLDER, exist_ok=True)


def load_users():
    if not os.path.exists(USER_FILE):
        save_users({})
        return {}

    try:
        with open(USER_FILE, "r", encoding="utf-8") as file:
            content = file.read().strip()

        if content == "":
            save_users({})
            return {}

        users = json.loads(content)

        if not isinstance(users, dict):
            save_users({})
            return {}

        return users

    except json.JSONDecodeError:
        print("users.json is corrupted. Resetting it safely.")
        save_users({})
        return {}


def save_users(users):
    with open(USER_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=4)


@app.route("/")
def home():
    if "user" in session:
        return redirect(url_for("index"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        users = load_users()

        if username in users and check_password_hash(users[username]["password"], password):
            session["user"] = username
            return redirect(url_for("index"))

        flash("Invalid username or password.")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("All fields are required.")
            return redirect(url_for("signup"))

        users = load_users()

        if username in users:
            flash("Username already exists. Please login.")
            return redirect(url_for("login"))

        users[username] = {
            "email": email,
            "password": generate_password_hash(password)
        }

        save_users(users)

        flash("Account created successfully. Please login.")
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        new_password = request.form.get("new_password", "")

        if not username or not email or not new_password:
            flash("All fields are required.")
            return redirect(url_for("forgot_password"))

        users = load_users()

        if username not in users:
            flash("No account found with this username.")
            return redirect(url_for("forgot_password"))

        if users[username]["email"].lower() != email:
            flash("Email does not match this username.")
            return redirect(url_for("forgot_password"))

        users[username]["password"] = generate_password_hash(new_password)
        save_users(users)

        flash("Password reset successful. Please login.")
        return redirect(url_for("login"))

    return render_template("forgot.html")


@app.route("/app", methods=["GET", "POST"])
def index():
    if "user" not in session:
        return redirect(url_for("login"))

    qr_image = None
    decoded_link = None

    if request.method == "POST":
        action = request.form.get("action")

        if action == "link_to_qr":
            link = request.form.get("link", "").strip()

            if link:
                qr = qrcode.make(link)
                filename = f"{session['user']}_{uuid.uuid4().hex[:8]}_qr.png"
                path = os.path.join(QR_FOLDER, filename)
                qr.save(path)
                qr_image = filename

        elif action == "qr_to_link":
            file = request.files.get("qr_file")

            if file and file.filename:
                filename = secure_filename(file.filename)
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                file.save(filepath)

                try:
                    image = Image.open(filepath)
                    result = decode(image)

                    if result:
                        decoded_link = result[0].data.decode("utf-8")
                    else:
                        decoded_link = "No QR code found in this image."

                except Exception:
                    decoded_link = "Could not read this image. Please upload a valid QR image."

    return render_template(
        "index.html",
        qr_image=qr_image,
        decoded_link=decoded_link,
        username=session.get("user")
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)