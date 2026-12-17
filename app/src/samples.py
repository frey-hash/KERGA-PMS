"""Fictional Ethiopian records for a separate, explicitly marked classroom database."""

from datetime import date, timedelta

from database import log, now, store
from migration import snapshot, verify
from validation import Invalid, key, person, phone

# Use fictional contacts for classroom testing only. Never call any displayed number.
PEOPLE = (
    ("Meseret Kebede", "Female", 34, "O+", "Wolkite, Central Ethiopia"),
    ("Abel Tesfaye", "Male", 29, "A+", "Bole, Addis Ababa"),
    ("Lensa Daba", "Female", 57, "AB-", "Adama, Oromia"),
    ("Robel Girma", "Male", 65, "B+", "Bahir Dar, Amhara"),
    ("Mika Solomon", "Other", 9, "Unknown", "Arada, Addis Ababa"),
    ("Noah Bekele", "Male", 21, "O-", "Dire Dawa"),
    ("Selam Kebede", "Female", 44, "B-", "Yeka, Addis Ababa"),
    ("Eden Tilahun", "Female", 18, "A-", "Gondar, Amhara"),
    ("Tadele Ali", "Male", 68, "O+", "Hawassa, Sidama"),
    ("Samira Ahmed", "Female", 25, "A+", "Harar, Harari"),
    ("Bereket Tola", "Male", 15, "B+", "Jimma, Oromia"),
    ("Hiwot Abebe", "Female", 31, "AB+", "Mekelle, Tigray"),
    ("Yonas Hailu", "Male", 52, "O+", "Woliso, Oromia"),
    ("Hana Begna", "Female", 45, "AB-", "Hosanna, Central Ethiopia"),
    ("Kidus Mulu", "Male", 7, "B-", "Butajira, Central Ethiopia"),
    ("Aster Negash", "Female", 37, "O-", "Dilla, South Ethiopia"),
    ("Fikru Kassa", "Male", 23, "A+", "Arba Minch, South Ethiopia"),
    ("Mekdes Fikre", "Female", 26, "O+", "Sebeta, Oromia"),
    ("Dawit Alemu", "Male", 40, "B+", "Debre Birhan, Amhara"),
    ("Tigist Assefa", "Female", 63, "AB+", "Shashemene, Oromia"),
    ("Fitsum Tadesse", "Male", 13, "A-", "Woldia, Amhara"),
    ("Rahel Yared", "Female", 22, "B+", "Wolkite, Central Ethiopia"),
    ("Henok Getachew", "Male", 36, "O+", "Kirkos, Addis Ababa"),
    ("ሰላም አበበ", "Female", 28, "A+", "Wolkite, Central Ethiopia"),
)
DOCTORS = (
    ("Meron Tadesse", "General Practice", "Available"),
    ("Yohannes Abera", "Internal Medicine", "Available"),
    ("Tigist Alemu", "Pediatrics", "Available"),
    ("Samuel Getachew", "Dentistry", "Available"),
    ("Mulu Ayele", "Dermatology", "On Leave"),
    ("Dawit Hussen", "Ophthalmology", "Unavailable"),
)
# Patient and doctor positions, day relative to reset, time and booking state.
SCHEDULE = (
    (0, 0, -20, "09:00", "Completed"),
    (1, 1, -14, "11:00", "Completed"),
    (4, 2, -11, "10:00", "Completed"),
    (6, 3, -9, "14:00", "Cancelled"),
    (8, 1, -7, "09:00", "Completed"),
    (10, 2, -5, "10:00", "No-show"),
    (12, 0, -3, "13:30", "Completed"),
    (13, 3, -1, "15:00", "Completed"),
    (15, 0, 0, "09:30", "Scheduled"),
    (16, 1, 0, "14:00", "Confirmed"),
    (20, 2, 1, "09:00", "Confirmed"),
    (23, 0, 1, "10:30", "Scheduled"),
    (21, 3, 2, "11:00", "Confirmed"),
    (22, 1, 3, "14:30", "Scheduled"),
)
SERVICES = (
    "Consultation",
    "Follow-up Visit",
    "Registration",
    "Laboratory Service",
    "Consultation",
    "Medical Procedure",
)


def sample_state(db):
    row = db.execute("SELECT value FROM settings WHERE name='sample_state'").fetchone()
    return row[0] if row else None


def seed(db, actor):
    """Use the normal ID allocator. A partial import rolls back with the caller."""
    if sample_state(db) not in ("new", "empty"):
        raise Invalid("Samples require an empty, marked demonstration workspace.")
    today = date.today()

    def day(offset):
        return (today + timedelta(days=offset)).isoformat()

    patients = []
    for i, (name, gender, years, blood, address) in enumerate(PEOPLE):
        dob = date(today.year - years, 1 + i % 12, 1 + i % 25)
        if (dob.month, dob.day) > (today.month, today.day):
            dob = dob.replace(year=dob.year - 1)
        values = dict(
            name=person(name),
            name_key=key(name),
            gender=gender,
            dob=str(dob),
            blood=blood,
            address=address,
            phone=phone(f"090000{i + 1:04d}"),
            registered_by=actor,
            registered=day(-max(0, (20 - i) * 2)),
            status="Inactive" if i in (2, 7, 11) else "Active",
        )
        patients.append(store(db, "patients", values))
    doctors = []
    for i, (name, specialty, availability) in enumerate(DOCTORS):
        values = dict(
            name=person(name),
            specialty=specialty,
            availability=availability,
            status="Active",
            phone=phone(f"070000{i + 1:04d}"),
            registered=day(-60 + i),
            registered_by=actor,
        )
        doctors.append(store(db, "doctors", values))
    completed = 0
    for patient, doctor, offset, hour, status in SCHEDULE:
        visit = day(offset)
        stamp = visit + " " + hour + ":00" if offset < 0 else now()
        metadata = dict(created=stamp, updated=stamp, created_by=actor)
        links = dict(patient_id=patients[patient], doctor_id=doctors[doctor])
        booking = store(
            db,
            "appointments",
            dict(
                **links,
                **metadata,
                starts=visit + " " + hour + ":00",
                minutes=30,
                status=status,
                reason="Follow-up visit" if patient % 2 else "Routine appointment",
            ),
        )
        if status != "Completed":
            continue
        # These fixed, non-prescriptive placeholders are only for software exercises.
        notes = dict(
            symptoms="No concern reported in this fictional example.",
            diagnosis="Sample record only",
            treatment="Classroom documentation exercise.",
            medication="Not Prescribed",
            notes="Fictional visit for demonstration.",
        )
        store(db, "medical", dict(**links, **metadata, **notes, visit=visit, appointment_id=booking))
        price = (35000, 50000, 15000, 45000, 35000, 60000)[completed]
        paid = (35000, 20000, 0, 45000, 10000, 0)[completed]
        bill = store(
            db,
            "bills",
            dict(
                **metadata,
                patient_id=patients[patient],
                appointment_id=booking,
                billed=visit,
                service=SERVICES[completed],
                total=price,
                paid=paid,
                cancelled=int(completed == 5),
            ),
        )
        if paid:
            method = ("Cash", "Mobile Payment", "Other", "Bank Transfer", "Cash")[completed]
            db.execute(
                """INSERT INTO payments(bill_id,amount,method,paid_on,recorded_by,recorded_at)
                          VALUES(?,?,?,?,?,?)""",
                (bill, paid, method, visit, actor, stamp),
            )
        completed += 1
    db.execute("UPDATE settings SET value='populated' WHERE name='sample_state'")
    log(db, actor, "Ethiopian demo records loaded", module="Demo")
    verify(db)


def reset_demo(clinic, *, clear=False, confirmed=False):
    """Admin-only reset. Retain accounts, audit records, settings and issued IDs."""
    with clinic.access("settings", True, admin_only=True) as db:
        if not sample_state(db) or confirmed is not True:
            raise Invalid("Only a confirmed demo workspace can be reset.")
        safety = snapshot(clinic.database.path, "before-demo-reset")
        for table in ("payments", "bills", "medical", "appointments", "doctors", "patients"):
            db.execute(f"DELETE FROM {table}")
        db.execute("UPDATE settings SET value='empty' WHERE name='sample_state'")
        log(db, clinic.actor, "Demo records cleared", module="Demo")
        if not clear:
            seed(db, clinic.actor)
        verify(db)
    return safety
