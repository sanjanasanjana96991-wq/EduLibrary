import os
import json
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_from_directory, abort
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "change-this-secret-before-publishing"
)
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(BASE_DIR, "edulibrary.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

db = SQLAlchemy(app)

ALLOWED_EXTENSIONS = {
    "pdf", "mp4", "ppt", "pptx", "doc", "docx", "txt", "jpg", "png"
}


# ---------------- DATABASE MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="Student")


class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    class_name = db.Column(db.String(30), nullable=False)
    subject = db.Column(db.String(80), nullable=False)
    material_type = db.Column(db.String(30), nullable=False)
    description = db.Column(db.Text)
    filename = db.Column(db.String(255), nullable=False)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    class_name = db.Column(db.String(30), nullable=False)
    subject = db.Column(db.String(80), nullable=False)
    questions_json = db.Column(db.Text, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class Attempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quiz.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    taken_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------- USER FUNCTIONS ----------------

def current_user():
    if "user_id" not in session:
        return None

    return db.session.get(User, session["user_id"])


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        return fn(*args, **kwargs)

    return wrapper


def role_required(role):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()

            if not user:
                return redirect(url_for("login"))

            if user.role != role:
                abort(403)

            return fn(*args, **kwargs)

        return wrapper

    return decorator


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.context_processor
def inject_user():
    return {"logged_user": current_user()}


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("home.html")


# ---------------- REGISTRATION ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "Student")

        if not name or not email or len(password) < 6 or role not in ["Student", "Teacher"]:

            flash(
                "Enter all details. Password must contain at least 6 characters.",
                "error"
            )

        elif User.query.filter_by(email=email).first():

            flash("This email is already registered. Please log in.", "error")

        else:

            user = User(
                full_name=name,
                email=email,
                password_hash=generate_password_hash(password),
                role=role
            )

            db.session.add(user)
            db.session.commit()

            session["user_id"] = user.id

            flash("Account created successfully!", "success")

            return redirect(url_for("dashboard"))

    return render_template("register.html")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):

            session.clear()
            session["user_id"] = user.id

            return redirect(url_for("dashboard"))

        flash("Incorrect email or password.", "error")

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()

    flash("You have logged out.", "success")

    return redirect(url_for("home"))


# ---------------- DASHBOARD REDIRECTION ----------------

@app.route("/dashboard")
@login_required
def dashboard():

    user = current_user()

    if user.role == "Teacher":
        return redirect(url_for("teacher_dashboard"))

    return redirect(url_for("student_dashboard"))


# ---------------- STUDENT DASHBOARD ----------------

@app.route("/student")
@login_required
@role_required("Student")
def student_dashboard():

    user = current_user()

    attempts = Attempt.query.filter_by(
        student_id=user.id
    ).order_by(Attempt.taken_at.desc()).all()

    return render_template(
        "student_dashboard.html",
        name=user.full_name,
        materials=Material.query.order_by(
            Material.created_at.desc()
        ).limit(6).all(),
        quizzes=Quiz.query.all(),
        attempts=attempts
    )


# ---------------- TEACHER DASHBOARD ----------------

@app.route("/teacher")
@login_required
@role_required("Teacher")
def teacher_dashboard():

    user = current_user()

    return render_template(
        "teacher_dashboard.html",

        # Display the actual logged-in teacher's name
        name=user.full_name,

        materials=Material.query.filter_by(
            uploaded_by=user.id
        ).order_by(
            Material.created_at.desc()
        ).all(),

        quizzes=Quiz.query.filter_by(
            created_by=user.id
        ).all(),

        attempts=Attempt.query.order_by(
            Attempt.taken_at.desc()
        ).limit(10).all()
    )


# ---------------- DIGITAL LIBRARY ----------------

@app.route("/library")
def library():

    class_name = request.args.get("class_name", "")
    subject = request.args.get("subject", "")
    material_type = request.args.get("material_type", "")

    query = Material.query

    if class_name:
        query = query.filter_by(class_name=class_name)

    if subject:
        query = query.filter_by(subject=subject)

    if material_type:
        query = query.filter_by(material_type=material_type)

    return render_template(
        "library.html",
        materials=query.order_by(
            Material.created_at.desc()
        ).all(),
        selected_class=class_name,
        selected_subject=subject,
        selected_type=material_type
    )


# ---------------- UPLOAD MATERIAL ----------------

@app.route("/upload", methods=["GET", "POST"])
@login_required
@role_required("Teacher")
def upload():

    if request.method == "POST":

        f = request.files.get("file")
        title = request.form.get("title", "").strip()

        if not title or not f or not f.filename or not allowed_file(f.filename):

            flash(
                "Enter a title and choose a supported file (PDF, video, document or image).",
                "error"
            )

        else:

            filename = secure_filename(f.filename)

            filename = (
                f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{filename}"
            )

            f.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

            item = Material(
                title=title,
                class_name=request.form.get("class_name", "Class 8"),
                subject=request.form.get("subject", "General"),
                material_type=request.form.get(
                    "material_type", "Book/Note (PDF)"
                ),
                description=request.form.get("description", ""),
                filename=filename,
                uploaded_by=current_user().id
            )

            db.session.add(item)
            db.session.commit()

            flash("Learning material uploaded successfully.", "success")

            return redirect(url_for("teacher_dashboard"))

    return render_template("upload.html")


# ---------------- OPEN UPLOADED FILE ----------------

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename,
        as_attachment=False
    )


# ---------------- DELETE MATERIAL ----------------

@app.route("/delete-material/<int:item_id>", methods=["POST"])
@login_required
@role_required("Teacher")
def delete_material(item_id):

    item = Material.query.get_or_404(item_id)

    if item.uploaded_by != current_user().id:
        abort(403)

    path = os.path.join(app.config["UPLOAD_FOLDER"], item.filename)

    if os.path.exists(path):
        os.remove(path)

    db.session.delete(item)
    db.session.commit()

    flash("Material deleted.", "success")

    return redirect(url_for("teacher_dashboard"))


# ---------------- CREATE QUIZ ----------------

@app.route("/create-quiz", methods=["GET", "POST"])
@login_required
@role_required("Teacher")
def create_quiz():

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        questions = []
        valid = True

        for i in range(1, 6):

            q = request.form.get(f"q{i}", "").strip()

            options = [
                request.form.get(f"q{i}_a", "").strip(),
                request.form.get(f"q{i}_b", "").strip(),
                request.form.get(f"q{i}_c", "").strip(),
                request.form.get(f"q{i}_d", "").strip()
            ]

            answer = request.form.get(f"q{i}_answer", "")

            if q:

                if not all(options) or answer not in ["0", "1", "2", "3"]:
                    valid = False

                questions.append({
                    "question": q,
                    "options": options,
                    "answer": int(answer)
                })

        if not title or not questions or not valid:

            flash(
                "Add a quiz title and complete each question and its four options and correct answer.",
                "error"
            )

        else:

            quiz = Quiz(
                title=title,
                class_name=request.form.get("class_name", "Class 8"),
                subject=request.form.get("subject", "Science"),
                questions_json=json.dumps(questions),
                created_by=current_user().id
            )

            db.session.add(quiz)
            db.session.commit()

            flash("Quiz created successfully.", "success")

            return redirect(url_for("teacher_dashboard"))

    return render_template("create_quiz.html")


# ---------------- STUDENT QUIZ LIST ----------------

@app.route("/quiz")
@login_required
@role_required("Student")
def quiz_list():

    return render_template(
        "quiz_list.html",
        quizzes=Quiz.query.all()
    )


# ---------------- TAKE QUIZ ----------------

@app.route("/quiz/<int:quiz_id>", methods=["GET", "POST"])
@login_required
@role_required("Student")
def take_quiz(quiz_id):

    quiz = Quiz.query.get_or_404(quiz_id)

    questions = json.loads(quiz.questions_json)

    if request.method == "POST":

        score = 0

        for i, q in enumerate(questions):

            if request.form.get(f"answer_{i}") == str(q["answer"]):
                score += 1

        attempt = Attempt(
            quiz_id=quiz.id,
            student_id=current_user().id,
            score=score,
            total=len(questions)
        )

        db.session.add(attempt)
        db.session.commit()

        return render_template(
            "result.html",
            score=score,
            total=len(questions),
            quiz=quiz
        )

    return render_template(
        "quiz.html",
        quiz=quiz,
        questions=questions
    )


# ---------------- STUDENT PROGRESS ----------------

@app.route("/progress")
@login_required
@role_required("Student")
def progress():

    attempts = Attempt.query.filter_by(
        student_id=current_user().id
    ).order_by(
        Attempt.taken_at.desc()
    ).all()

    return render_template(
        "progress.html",
        attempts=attempts
    )


# ---------------- ABOUT ----------------

@app.route("/about")
def about():

    return render_template("about.html")


# ---------------- CONTACT ----------------

@app.route("/contact")
def contact():

    return render_template("contact.html")


# ---------------- ERROR HANDLERS ----------------

@app.errorhandler(403)
def forbidden(e):

    return render_template(
        "message.html",
        heading="Access denied",
        message="You do not have permission to open this page."
    ), 403


@app.errorhandler(404)
def not_found(e):

    return render_template(
        "message.html",
        heading="Page not found",
        message="The page you requested does not exist."
    ), 404


# ---------------- CREATE DATABASE ----------------

with app.app_context():
    db.create_all()


# ---------------- RUN WEBSITE ----------------

if __name__ == "__main__":
    app.run(debug=True)