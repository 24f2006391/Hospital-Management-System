from flask import Blueprint, render_template, request, redirect, session, url_for, flash
from models import User, Doctor, Patient , db

routes = Blueprint("routes", __name__)

# --------------------------------
# HOME
# --------------------------------
@routes.route("/")
def home():
    return "Welcome to Hospital Management System API"


# --------------------------------
# PATIENT REGISTRATION
# --------------------------------
@routes.route("/patient/register", methods=["GET", "POST"])
def patient_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        # Check if user exists
        if User.query.filter_by(email=email).first():
            return "User already exists"

        # Create User
        user = User(name=name, email=email, password=password, role="patient")
        db.session.add(user)
        db.session.commit()

        # Create Patient profile
        patient = Patient(user_id=user.id)
        db.session.add(patient)
        db.session.commit()

        return "Patient Registered Successfully"

    return "Patient Registration Page"


# --------------------------------
# LOGIN (ADMIN + DOCTOR + PATIENT)
# --------------------------------
@routes.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email, password=password).first()

        if not user:
            return "Invalid credentials"

        # Store session
        session["user_id"] = user.id
        session["role"] = user.role

        # Redirect based on role
        if user.role == "admin":
            return redirect(url_for("routes.admin_dashboard"))
        elif user.role == "doctor":
            return redirect(url_for("routes.doctor_dashboard"))
        elif user.role == "patient":
            return redirect(url_for("routes.patient_dashboard"))

    return "Login Page"


# --------------------------------
# ADMIN DASHBOARD
# --------------------------------
@routes.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return "Not Authorized"

    return "Admin Dashboard"


# --------------------------------
# DOCTOR DASHBOARD
# --------------------------------
@routes.route("/doctor/dashboard")
def doctor_dashboard():
    if session.get("role") != "doctor":
        return "Not Authorized"

    return "Doctor Dashboard"


# --------------------------------
# PATIENT DASHBOARD
# --------------------------------
@routes.route("/patient/dashboard")
def patient_dashboard():
    if session.get("role") != "patient":
        return "Not Authorized"

    return "Patient Dashboard"


# --------------------------------
# ADMIN ADDS DOCTOR
# --------------------------------
@routes.route("/admin/add_doctor", methods=["GET", "POST"])
def add_doctor():
    if session.get("role") != "admin":
        return "Not Authorized"

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        specialization = request.form["specialization"]

        # Check if exists
        if User.query.filter_by(email=email).first():
            return "Doctor already exists"

        # Create User
        user = User(name=name, email=email, password=password, role="doctor")
        db.session.add(user)
        db.session.commit()

        # Create Doctor Profile
        doctor = Doctor(
            user_id=user.id,
            specialization=specialization
        )
        db.session.add(doctor)
        db.session.commit()

        return "Doctor Added Successfully"

    return "Admin Add Doctor Page"


# --------------------------------
# LOGOUT
# --------------------------------
@routes.route("/logout")
def logout():
    session.clear()
    return "Logged Out"
