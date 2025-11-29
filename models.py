from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# -----------------------------
# USER BASE MODEL (Admin, Doctor, Patient)
# -----------------------------
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), nullable=False)   # admin / doctor / patient
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Only doctors will have a department
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=True)

    # Relationships
    department = db.relationship("Department", back_populates="doctors")
    patient_profile = db.relationship("Patient", back_populates="user", uselist=False)
    doctor_profile = db.relationship("Doctor", back_populates="user", uselist=False)

    appointments_as_patient = db.relationship(
        "Appointment", back_populates="patient", foreign_keys="Appointment.patient_id"
    )

    appointments_as_doctor = db.relationship(
        "Appointment", back_populates="doctor", foreign_keys="Appointment.doctor_id"
    )


# -----------------------------
# DOCTOR MODEL
# -----------------------------
class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)

    qualification = db.Column(db.String(200))
    experience = db.Column(db.Integer)  # years
    fees = db.Column(db.Integer)

    user = db.relationship("User", back_populates="doctor_profile")


# -----------------------------
# PATIENT MODEL
# -----------------------------
class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)

    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    address = db.Column(db.String(300))

    user = db.relationship("User", back_populates="patient_profile")


# -----------------------------
# DEPARTMENT / SPECIALIZATION
# -----------------------------
class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.String(300))

    # Doctors in this department (link via USER table)
    doctors = db.relationship("User", back_populates="department")


# -----------------------------
# APPOINTMENT MODEL
# -----------------------------
class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(50), nullable=False)
    time = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), default="scheduled")  # scheduled / completed / cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Appointment relationships
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    treatment_id = db.Column(db.Integer, db.ForeignKey("treatments.id"), nullable=True)

    patient = db.relationship("User", foreign_keys=[patient_id], back_populates="appointments_as_patient")
    doctor = db.relationship("User", foreign_keys=[doctor_id], back_populates="appointments_as_doctor")

    treatment = db.relationship("Treatment", back_populates="appointment")


# -----------------------------
# TREATMENT MODEL
# -----------------------------
class Treatment(db.Model):
    __tablename__ = "treatments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500))

    appointment = db.relationship("Appointment", back_populates="treatment", uselist=False)
