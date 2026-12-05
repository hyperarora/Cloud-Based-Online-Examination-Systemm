
from flask import Flask, render_template, request, redirect, url_for, flash, session
from database import db, User, Exam, Question, Option, Answer, Result
from flask_bcrypt import Bcrypt

app = Flask(__name__)

app.config["SECRET_KEY"] = "change-this-to-a-long-random-secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///exam.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
bcrypt = Bcrypt(app)

with app.app_context():
    db.create_all()


# --------------------------------
# HOME PAGE
# --------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------
# STUDENT AND TEACHER REGISTRATION
# --------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form["role"]

        if not name or not email or len(password) < 8:
            flash("Enter valid details and a password of at least 8 characters.")
            return redirect(url_for("register"))

        if role not in ["student", "teacher"]:
            flash("Invalid role selected.")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered!")
            return redirect(url_for("register"))

        hashed_password = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        new_user = User(
            name=name,
            email=email,
            password=hashed_password,
            role=role
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


# --------------------------------
# LOGIN
# --------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password, password):
            session.clear()
            session["user_id"] = user.id
            session["role"] = user.role

            if user.role == "student":
                return redirect(url_for("student_dashboard"))
            elif user.role == "teacher":
                return redirect(url_for("teacher_dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# --------------------------------
# STUDENT DASHBOARD
# --------------------------------

@app.route("/student")
def student_dashboard():
    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("login"))

    user = db.session.get(User, session["user_id"])
    exams = Exam.query.all()

    completed_results = Result.query.filter_by(
        student_id=user.id
    ).all()

    completed_exam_ids = {
        result.exam_id for result in completed_results
    }

    return render_template(
        "student.html",
        user=user,
        exams=exams,
        completed_exam_ids=completed_exam_ids
    )


# --------------------------------
# STUDENT RESULT HISTORY
# --------------------------------

@app.route("/student-results")
def student_results():
    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("login"))

    student_id = session["user_id"]

    records = db.session.query(Result, Exam).join(
        Exam, Result.exam_id == Exam.id
    ).filter(
        Result.student_id == student_id
    ).order_by(
        Result.id.desc()
    ).all()

    history = []

    for result, exam in records:
        total_marks = sum(
            question.marks or 0
            for question in exam.questions
        )

        percentage = (
            (result.score / total_marks) * 100
            if total_marks > 0 else 0
        )

        if percentage >= 90:
            grade = "A+"
        elif percentage >= 80:
            grade = "A"
        elif percentage >= 70:
            grade = "B"
        elif percentage >= 60:
            grade = "C"
        elif percentage >= 40:
            grade = "D"
        else:
            grade = "F"

        history.append({
            "result": result,
            "exam": exam,
            "total_marks": total_marks,
            "percentage": round(percentage, 2),
            "grade": grade
        })

    return render_template(
        "results.html",
        history=history
    )


# --------------------------------
# TEACHER DASHBOARD
# --------------------------------

@app.route("/teacher")
def teacher_dashboard():
    if "user_id" not in session or session.get("role") != "teacher":
        return redirect(url_for("login"))

    user = db.session.get(User, session["user_id"])

    exams = Exam.query.filter_by(
        teacher_id=user.id
    ).all()

    return render_template(
        "teacher.html",
        user=user,
        exams=exams
    )


# --------------------------------
# CREATE EXAMINATION
# --------------------------------

@app.route("/create-exam", methods=["GET", "POST"])
def create_exam():
    if "user_id" not in session or session.get("role") != "teacher":
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"].strip()
        duration = request.form.get("duration", type=int)

        if not title or not duration or duration <= 0:
            flash("Enter a valid exam title and duration.")
            return redirect(url_for("create_exam"))

        exam = Exam(
            title=title,
            duration=duration,
            teacher_id=session["user_id"]
        )

        db.session.add(exam)
        db.session.commit()

        flash("Examination created successfully!")
        return redirect(url_for("teacher_dashboard"))

    return render_template("create_exam.html")


# --------------------------------
# ADD QUESTIONS TO EXAMINATION
# --------------------------------

@app.route("/add-question/<int:exam_id>", methods=["GET", "POST"])
def add_question(exam_id):
    if "user_id" not in session or session.get("role") != "teacher":
        return redirect(url_for("login"))

    exam = Exam.query.filter_by(
        id=exam_id,
        teacher_id=session["user_id"]
    ).first_or_404()

    if request.method == "POST":
        question_text = request.form["question"].strip()
        marks = request.form.get("marks", type=int)

        options = [
            request.form.get("option1", "").strip(),
            request.form.get("option2", "").strip(),
            request.form.get("option3", "").strip(),
            request.form.get("option4", "").strip()
        ]

        correct = request.form.get("correct")

        if (
            not question_text
            or not marks
            or marks <= 0
            or any(not option for option in options)
            or correct not in ["1", "2", "3", "4"]
        ):
            flash("Please complete all question details.")
            return redirect(
                url_for("add_question", exam_id=exam.id)
            )

        question = Question(
            exam_id=exam.id,
            question_text=question_text,
            marks=marks
        )

        db.session.add(question)
        db.session.flush()

        for index, option_text in enumerate(options, start=1):
            option = Option(
                question_id=question.id,
                option_text=option_text,
                is_correct=(str(index) == correct)
            )

            db.session.add(option)

        db.session.commit()

        flash("Question added successfully!")
        return redirect(
            url_for("add_question", exam_id=exam.id)
        )

    return render_template(
        "add_question.html",
        exam=exam
    )


# --------------------------------
# START EXAMINATION
# --------------------------------

@app.route("/start-exam/<int:exam_id>")
def start_exam(exam_id):
    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("login"))

    exam = db.session.get(Exam, exam_id)

    if exam is None:
        flash("Examination not found.")
        return redirect(url_for("student_dashboard"))

    existing_result = Result.query.filter_by(
        student_id=session["user_id"],
        exam_id=exam_id
    ).first()

    if existing_result:
        flash("You have already completed this examination.")
        return redirect(url_for("student_dashboard"))

    return render_template("take_exam.html", exam=exam)


# --------------------------------
# SUBMIT EXAMINATION
# --------------------------------

@app.route("/submit-exam/<int:exam_id>", methods=["POST"])
def submit_exam(exam_id):
    if "user_id" not in session or session.get("role") != "student":
        return redirect(url_for("login"))

    exam = db.session.get(Exam, exam_id)

    if exam is None:
        flash("Examination not found.")
        return redirect(url_for("student_dashboard"))

    existing_result = Result.query.filter_by(
        student_id=session["user_id"],
        exam_id=exam_id
    ).first()

    if existing_result:
        flash("You have already submitted this examination.")
        return redirect(url_for("student_dashboard"))

    student_id = session["user_id"]
    questions = exam.questions

    score = 0
    total_marks = sum(question.marks or 0 for question in questions)

    for question in questions:
        selected_id = request.form.get(
            f"question_{question.id}"
        )

        if not selected_id:
            continue

        try:
            selected_id = int(selected_id)
        except (ValueError, TypeError):
            continue

        selected_option = Option.query.filter_by(
            id=selected_id,
            question_id=question.id
        ).first()

        if selected_option is None:
            continue

        answer = Answer(
            student_id=student_id,
            question_id=question.id,
            selected_option_id=selected_option.id
        )

        db.session.add(answer)

        if selected_option.is_correct:
            score += question.marks or 0

    result = Result(
        student_id=student_id,
        exam_id=exam.id,
        score=score
    )

    db.session.add(result)
    db.session.commit()

    return render_template(
        "result.html",
        exam=exam,
        score=score,
        total_marks=total_marks
    )


# --------------------------------
# LOGOUT
# --------------------------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))



# --------------------------------
# TEACHER RESULTS AND PERFORMANCE ANALYTICS
# --------------------------------

@app.route("/teacher-results")
def teacher_results():

    if "user_id" not in session or session.get("role") != "teacher":
        return redirect(url_for("login"))

    records = db.session.query(Result, Exam, User).join(
        Exam, Result.exam_id == Exam.id
    ).join(
        User, Result.student_id == User.id
    ).filter(
        Exam.teacher_id == session["user_id"]
    ).order_by(
        Result.id.desc()
    ).all()

    history = []

    for result, exam, student in records:

        total_marks = sum(
            question.marks or 0
            for question in exam.questions
        )

        percentage = (
            (result.score / total_marks) * 100
            if total_marks > 0 else 0
        )

        if percentage >= 90:
            grade = "A+"
        elif percentage >= 80:
            grade = "A"
        elif percentage >= 70:
            grade = "B"
        elif percentage >= 60:
            grade = "C"
        elif percentage >= 40:
            grade = "D"
        else:
            grade = "F"

        history.append({
            "student": student,
            "exam": exam,
            "score": result.score,
            "total_marks": total_marks,
            "percentage": round(percentage, 2),
            "grade": grade
        })

    # PERFORMANCE ANALYTICS

    total_submissions = len(history)

    percentages = [
        item["percentage"] for item in history
    ]

    average_percentage = (
        sum(percentages) / total_submissions
        if total_submissions > 0 else 0
    )

    highest_percentage = (
        max(percentages) if percentages else 0
    )

    lowest_percentage = (
        min(percentages) if percentages else 0
    )

    pass_count = sum(
        1 for p in percentages if p >= 40
    )

    fail_count = total_submissions - pass_count

    return render_template(
        "teacher_results.html",
        history=history,
        total_submissions=total_submissions,
        average_percentage=round(average_percentage, 2),
        highest_percentage=round(highest_percentage, 2),
        lowest_percentage=round(lowest_percentage, 2),
        pass_count=pass_count,
        fail_count=fail_count
    )



# --------------------------------
# RUN APPLICATION
# --------------------------------

if __name__ == "__main__":
    app.run(debug=True)
