from flask import Blueprint, render_template, request, redirect, session, url_for
from datetime import datetime, timedelta , date , time
from models import db, User, Doctor, Patient, Appointment, Treatment, Availability

routes = Blueprint("routes", __name__)


# -------------------- HOME / AUTH --------------------
@routes.route("/")
def home():
    return redirect(url_for("routes.login"))


@routes.route("/login", methods=["GET", "POST"])
def login():
    message = None
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email, password=password).first()

        if not user:
            message = "Invalid email or password"
        else:
            session["user_id"] = user.id
            session["role"] = user.role
            session["username"] = user.username

            if user.role == "admin":
                return redirect(url_for("routes.admin_dashboard"))
            elif user.role == "doctor":
                return redirect(url_for("routes.doctor_dashboard"))
            else:
                return redirect(url_for("routes.patient_dashboard"))

    return render_template("login.html", message=message)


@routes.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("routes.login"))


# -------------------- PATIENT REGISTER --------------------
@routes.route("/patient/register", methods=["GET", "POST"])
def patient_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        age = request.form.get("age")
        gender = request.form.get("gender")
        address = request.form.get("address")

        if User.query.filter_by(email=email).first():
            return "User with this email already exists"

        user = User(username=name, email=email, password=password, role="patient")
        db.session.add(user)
        db.session.commit()

        patient = Patient(
            user_id=user.id,
            age=age if age else None,
            gender=gender,
            address=address,
        )
        db.session.add(patient)
        db.session.commit()

        return redirect(url_for("routes.login"))

    return render_template("register.html")


# ==================== ADMIN ROUTES ====================
@routes.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role")!="admin": return "Not authorized"
    return render_template("admin_dashboard.html",
        total_doctors=User.query.filter_by(role="doctor").count(),
        total_patients=User.query.filter_by(role="patient").count(),
        total_appointments=Appointment.query.count()
    )


### DOCTOR PAGE ###
@routes.route("/admin/doctors")
def admin_doctors():
    if session.get("role")!="admin": return "Not authorized"
    doctors = [{"id": u.id, "name": u.username, "email": u.email, "specialization": d.specialization}
               for d in Doctor.query.all() for u in [User.query.get(d.user_id)]]
    return render_template("admin_doctor.html", doctors=doctors,
        form_name="", form_email="", form_specialization="", doctor_id=""
    )

@routes.route("/admin/edit_doctor/<int:uid>")
def admin_edit_doctor(uid):
    user = User.query.get(uid)
    d = Doctor.query.filter_by(user_id=uid).first()
    doctors = [{"id": u.id, "name": u.username, "email": u.email, "specialization": d.specialization}
               for d in Doctor.query.all() for u in [User.query.get(d.user_id)]]
    return render_template("admin_doctor.html", doctors=doctors,
        form_name=user.username, form_email=user.email, form_specialization=d.specialization, doctor_id=uid
    )

@routes.route("/admin/save_doctor", methods=["POST"])
def admin_save_doctor():
    uid = request.form["doctor_id"]
    if uid:   # update
        u = User.query.get(uid)
        u.username, u.email = request.form["name"], request.form["email"]
        d = Doctor.query.filter_by(user_id=uid).first()
        d.specialization = request.form["specialization"]
        if request.form["password"]: u.password = request.form["password"]
    else:     # create
        u = User(username=request.form["name"], email=request.form["email"], password=request.form["password"], role="doctor")
        db.session.add(u); db.session.commit()
        db.session.add(Doctor(user_id=u.id, specialization=request.form["specialization"]))
    db.session.commit()
    return redirect(url_for("routes.admin_doctors"))

@routes.route("/admin/delete_doctor", methods=["POST"])
def admin_delete_doctor():
    uid = request.form["user_id"]
    Appointment.query.filter(Appointment.doctor_id==uid).delete()
    Doctor.query.filter_by(user_id=uid).delete()
    User.query.get(uid); db.session.delete(User.query.get(uid)); db.session.commit()
    return redirect(url_for("routes.admin_doctors"))


### PATIENT PAGE ###
@routes.route("/admin/patients")
def admin_patients():
    if session.get("role")!="admin": return "Not authorized"
    patients = [{"id": u.id, "name": u.username, "email": u.email}
                for p in Patient.query.all() for u in [User.query.get(p.user_id)]]
    return render_template("admin_patients.html", patients=patients)

@routes.route("/admin/delete_patient", methods=["POST"])
def admin_delete_patient():
    uid = request.form["user_id"]
    Appointment.query.filter(Appointment.patient_id==uid).delete()
    Patient.query.filter_by(user_id=uid).delete()
    db.session.delete(User.query.get(uid)); db.session.commit()
    return redirect(url_for("routes.admin_patients"))


### APPOINTMENT PAGE ###
@routes.route("/admin/appointments")
def admin_appointments():
    if session.get("role")!="admin": return "Not authorized"
    upcoming = [{
        "id": a.id, "patient": User.query.get(a.patient_id).username,
        "doctor": User.query.get(a.doctor_id).username,
        "department": Doctor.query.filter_by(user_id=a.doctor_id).first().specialization,
        "patient_id": a.patient_id
    } for a in Appointment.query.all()]
    history_records = []
    if request.args.get("history"):
        pid = request.args.get("history")
        history_records = [{
            "diagnosis": t.diagnosis, "prescription": t.prescription, "medicine": t.treatment, "date": t.date
        } for t in Treatment.query.join(Appointment, Treatment.appointment_id == Appointment.id).filter(Appointment.patient_id==pid).all()]
    return render_template("admin_appointments.html", upcoming=upcoming, history_records=history_records)

# ===================== DOCTOR ROUTES =====================

@routes.route("/doctor/dashboard")
def doctor_dashboard():
    if session.get("role") != "doctor":
        return "Not Authorized"

    doctor_user = User.query.get(session["user_id"])
    doc_profile = Doctor.query.filter_by(user_id=doctor_user.id).first()
    specialization = doc_profile.specialization if doc_profile else ""

    # All appointments for this doctor (simple)
    apps = Appointment.query.filter_by(doctor_id=doctor_user.id).order_by(
        Appointment.date, Appointment.time
    ).all()

    upcoming = []
    patient_ids = set()
    for a in apps:
        pat = User.query.get(a.patient_id)
        if pat:
            upcoming.append({
                "id": a.id,
                "patient_id": pat.id,
                "patient_name": pat.username,
                "date": a.date,
                "time": a.time,
                "status": a.status,
            })
            patient_ids.add(pat.id)

    patients = []
    for pid in patient_ids:
        u = User.query.get(pid)
        if u:
            patients.append({"id": u.id, "name": u.username})

    return render_template(
        "doctor_dashboard.html",
        doctor_name=doctor_user.username,
        specialization=specialization,
        upcoming=upcoming,
        patients=patients,
    )


@routes.route("/doctor/mark_complete", methods=["POST"])
def doctor_mark_complete():
    if session.get("role") != "doctor":
        return "Not Authorized"
    appt_id = request.form["appointment_id"]
    appt = Appointment.query.get(appt_id)
    if appt:
        appt.status = "completed"
        db.session.commit()
    return redirect(url_for("routes.doctor_dashboard"))


@routes.route("/doctor/cancel", methods=["POST"])
def doctor_cancel():
    if session.get("role") != "doctor":
        return "Not Authorized"
    appt_id = request.form["appointment_id"]
    appt = Appointment.query.get(appt_id)
    if appt:
        appt.status = "cancelled"
        db.session.commit()
    return redirect(url_for("routes.doctor_dashboard"))


@routes.route("/doctor/update_history/<int:appointment_id>", methods=["GET", "POST"])
def doctor_update_history(appointment_id):
    if session.get("role") != "doctor":
        return "Not Authorized"

    appt = Appointment.query.get_or_404(appointment_id)
    patient = User.query.get(appt.patient_id)
    doctor_user = User.query.get(session["user_id"])
    doc_profile = Doctor.query.filter_by(user_id=doctor_user.id).first()
    specialization = doc_profile.specialization if doc_profile else ""

    record = Treatment.query.filter_by(appointment_id=appointment_id).first()

    if request.method == "POST":
        # We treat visit_type/tests_done/medicines as part of text fields
        visit_type = request.form.get("visit_type", "")
        tests_done = request.form.get("tests_done", "")
        diagnosis = request.form.get("diagnosis", "")
        prescription = request.form.get("prescription", "")
        medicines = request.form.get("medicines", "")

        text = f"{visit_type}|{tests_done}|{medicines}"

        if record:
            record.diagnosis = diagnosis
            record.treatment = text
            record.prescription = prescription
        else:
            record = Treatment(
                appointment_id=appointment_id,
                diagnosis=diagnosis,
                treatment=text,
                prescription=prescription,
                date=datetime.utcnow(),
            )
            db.session.add(record)

        db.session.commit()
        return redirect(url_for("routes.doctor_dashboard"))

    # For GET: pre-fill if exists
    visit_type = tests_done = medicines = ""
    if record and record.treatment:
        parts = record.treatment.split("|")
        if len(parts) >= 1: visit_type = parts[0]
        if len(parts) >= 2: tests_done = parts[1]
        if len(parts) >= 3: medicines = parts[2]

    return render_template(
        "doctor_update_history.html",
        appointment_id=appointment_id,
        patient_name=patient.username if patient else "",
        doctor_name=doctor_user.username,
        specialization=specialization,
        visit_type=visit_type,
        tests_done=tests_done,
        diagnosis=record.diagnosis if record else "",
        prescription=record.prescription if record else "",
        medicines=medicines,
    )


@routes.route("/doctor/view_history/<int:patient_id>")
def doctor_view_history(patient_id):
    if session.get("role") != "doctor":
        return "Not Authorized"

    patient = User.query.get_or_404(patient_id)
    doctor_user = User.query.get(session["user_id"])
    doc_profile = Doctor.query.filter_by(user_id=doctor_user.id).first()
    specialization = doc_profile.specialization if doc_profile else ""

    records_db = (
        Treatment.query.join(Appointment, Treatment.appointment_id == Appointment.id)
        .filter(Appointment.patient_id == patient_id)
        .all()
    )

    records = []
    for r in records_db:
        visit_type = tests_done = medicines = ""
        if r.treatment:
            parts = r.treatment.split("|")
            if len(parts) >= 1: visit_type = parts[0]
            if len(parts) >= 2: tests_done = parts[1]
            if len(parts) >= 3: medicines = parts[2]
        records.append({
            "visit_type": visit_type,
            "tests_done": tests_done,
            "diagnosis": r.diagnosis,
            "prescription": r.prescription,
            "medicines": medicines,
            "date": r.date.strftime("%Y-%m-%d"),
        })

    return render_template(
        "doctor_view_history.html",
        patient_name=patient.username,
        doctor_name=doctor_user.username,
        specialization=specialization,
        records=records,
    )


@routes.route("/doctor/availability")
def doctor_availability():
    doctor_id = session.get("user_id")

    today = datetime.now().date()
    week = [today + timedelta(days=i) for i in range(7)]

    availability = []

    for d in week:
        record = Availability.query.filter_by(doctor_id=doctor_id, date=str(d)).first()

        if record:      # existing availability
            availability.append({
                "date": d,
                "morning": record.morning,
                "evening": record.evening
            })
        else:           # not stored yet → show default off / off
            availability.append({
                "date": d,
                "morning": False,
                "evening": False
            })

    return render_template("doctor_availability.html", availability=availability)



@routes.route("/doctor/availability/save", methods=["POST"])
def save_availability():
    doctor_id = session.get("user_id")

    dates = request.form.getlist("date[]")
    mornings = request.form.getlist("morning[]")
    evenings = request.form.getlist("evening[]")

    for i in range(len(dates)):
        date = dates[i]
        morning = int(mornings[i])
        evening = int(evenings[i])

        record = Availability.query.filter_by(doctor_id=doctor_id, date=date).first()

        if record:
            record.morning = morning
            record.evening = evening
        else:
            new = Availability(
                doctor_id = doctor_id,
                date = date,
                morning = morning,
                evening = evening,
            )
            db.session.add(new)

    db.session.commit()

    return redirect(url_for("routes.doctor_availability"))



# ==================== PATIENT ROUTES ====================
@routes.route("/patient/dashboard")
def patient_dashboard():
    if session.get("role") != "patient":
        return redirect("/login")

    user = User.query.get(session["user_id"])
    patient = Patient.query.filter_by(user_id=user.id).first()

    # get all doctors
    doctors = User.query.filter_by(role="doctor").all()
    formatted_doctors = [{
        "id": d.id,
        "name": d.username,
        "specialization": Doctor.query.filter_by(user_id=d.id).first().specialization
    } for d in doctors]

    upcoming_raw = Appointment.query.filter_by(patient_id=user.id).all()
    upcoming = [{
        "id": a.id,
        "doctor_name": User.query.get(a.doctor_id).username,
        "specialization": Doctor.query.filter_by(user_id=a.doctor_id).first().specialization,
        "date": a.date,
        "time": a.time,
        "status": a.status
    } for a in upcoming_raw]

    return render_template(
        "patient_dashboard.html",
        patient_name=user.username,
        doctors=formatted_doctors,
        upcoming=upcoming
    )


# ---------------------------
# VIEW DOCTOR AVAILABILITY
# ---------------------------
@routes.route("/patient/doctor_availability")
def patient_doctor_availability():
    if session.get("role") != "patient":
        return redirect("/login")

    doctor_id = request.args.get("doctor_id")

    next7days = [(datetime.now().date() + timedelta(days=i)) for i in range(7)]
    availability = []

    for d in next7days:
        record = Availability.query.filter_by(doctor_id=doctor_id, date=str(d)).first()
        if record:
            slots = [
                {"time": "08:00 - 12:00", "available": record.morning},
                {"time": "04:00 - 09:00 pm", "available": record.evening}
            ]
        else:  # Doctor has not filled availability → assume unavailable
            slots = [
                {"time": "08:00 - 12:00", "available": False},
                {"time": "04:00 - 09:00 pm", "available": False}
            ]

        availability.append({"date": d, "slots": slots})

    return render_template(
        "patient_doctor_availability.html",
        doctor_id=doctor_id,
        availability=availability
    )


# ---------------------------
# BOOK APPOINTMENT (Direct)
# ---------------------------
@routes.route("/patient/book", methods=["POST"])
def book_appointment():
    if session.get("role") != "patient":
        return redirect("/login")

    appt = Appointment(
        patient_id=session["user_id"],
        doctor_id=request.form["doctor_id"],
        date=request.form["date"],
        time=request.form["time"],
        status="Scheduled"
    )
    db.session.add(appt)
    db.session.commit()

    return redirect(url_for("routes.patient_dashboard"))


# ---------------------------
# CANCEL APPOINTMENT
# ---------------------------
@routes.route("/patient/cancel", methods=["POST"])
def cancel_appointment():
    appointment_id = request.form.get("appointment_id")
    appointment = Appointment.query.get(appointment_id)

    if appointment:
        db.session.delete(appointment)
        db.session.commit()

    return redirect(url_for("routes.patient_dashboard"))




# ---------------------------
# PATIENT HISTORY PAGE
# ---------------------------
@routes.route("/patient/history")
def patient_history_page():
    if session.get("role") != "patient":
        return redirect("/login")

    user_id = session["user_id"]

    past_records = db.session.query(Treatment, Appointment, User).join(
        Appointment, Treatment.appointment_id == Appointment.id
    ).join(
        User, Appointment.doctor_id == User.id
    ).filter(
        Appointment.patient_id == user_id
    ).all()

    formatted = [{
        "id": t.appointment_id,
        "doctor": doc.username,
        "diagnosis": t.diagnosis,
        "treatment": t.treatment,
        "prescription": t.prescription,
        "date": t.date.strftime("%d-%m-%Y")
    } for t, a, doc in past_records]

    return render_template(
        "patient_history.html",
        past=formatted
    )


###       Profile Edit     ###
@routes.route("/patient/edit")
def patient_edit_profile():
    user = User.query.get(session["user_id"])
    patient = Patient.query.filter_by(user_id=user.id).first()
    return render_template("patient_edit.html", user=user, patient=patient)


@routes.route("/patient/edit/save", methods=["POST"])
def patient_edit_save():
    user = User.query.get(session["user_id"])
    patient = Patient.query.filter_by(user_id=user.id).first()

    user.username = request.form["name"]
    user.email = request.form["email"]
    patient.age = request.form["age"]
    patient.gender = request.form["gender"]
    patient.address = request.form["address"]
    db.session.commit()

    return redirect(url_for("routes.patient_dashboard"))
