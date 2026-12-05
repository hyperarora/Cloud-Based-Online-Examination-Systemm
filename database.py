from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)


class Exam(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"))

    questions = db.relationship(
        "Question",
        backref="exam",
        cascade="all, delete-orphan"
    )

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("exam.id"))
    question_text = db.Column(db.String(500), nullable=False)
    marks = db.Column(db.Integer, default=1)

    options = db.relationship(
        "Option",
        backref="question",
        cascade="all, delete-orphan"
    )

class Option(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(
        db.Integer, db.ForeignKey("question.id"),
        nullable=False
    )
    option_text = db.Column(db.String(250), nullable=False)
    is_correct = db.Column(db.Boolean, default=False)


class Answer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    question_id = db.Column(db.Integer, db.ForeignKey("question.id"))
    selected_option_id = db.Column(db.Integer, db.ForeignKey("option.id"))


class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    exam_id = db.Column(db.Integer, db.ForeignKey("exam.id"))
    score = db.Column(db.Integer, default=0)