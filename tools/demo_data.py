"""Opt-in fictional records for a new, separate KERGA database."""

import argparse
from datetime import date, timedelta
from getpass import getpass
from pathlib import Path

from auth import AuthService
from clinic import Clinic
from config import DATABASE_PATH
from database import Database
from validation import ValidationError, validate_account, validate_password

FICTIONAL_PATIENTS = (
    ("DEMO-001", "Amara Tesfaye", 32, "Female", "A+", "Active", "Bole, Addis Ababa"),
    ("DEMO-002", "Biruk Alemu", 14, "Male", "O+", "Active", "Adama, Oromia"),
    ("DEMO-003", "Lensa Daba", 57, "Female", "AB-", "Inactive", "Hawassa, Sidama"),
    ("DEMO-004", "Robel Girma", 65, "Male", "B+", "Active", "Bahir Dar, Amhara"),
    ("DEMO-005", "Mika Solomon", 9, "Other", "Unknown", "Active", "Arada, Addis Ababa"),
    ("DEMO-006", "Noah Bekele", 21, "Male", "O-", "Inactive", "Dire Dawa"),
    ("DEMO-007", "Selam Kebede", 44, "Female", "B-", "Active", "Yeka, Addis Ababa"),
    ("DEMO-008", "Eden Tilahun", 18, "Female", "A-", "Active", "Gondar, Amhara"),
)


def populate(clinic):
    today = date.today()
    ids = []
    for index, record in enumerate(FICTIONAL_PATIENTS, start=1):
        _, name, years, gender, blood_group, status, address = record
        # These birthdays are fictional and used only in an explicitly created demo.
        dob = date(today.year - years, index + 1, 10 + index)
        ids.append(
            clinic.save_patient(
                dict(
                    name=name,
                    dob=dob.isoformat(),
                    gender=gender,
                    blood=blood_group,
                    status=status,
                    address=address,
                    phone=f"090000{index:04d}",
                )
            )
        )
    doctor = clinic.save_doctor(
        dict(name="Tigist Alemu", specialty="General practice", phone="0700000001", availability="Available")
    )
    clinic.save_doctor(
        dict(name="Yosef Tadesse", specialty="Pediatrics", phone="0700000002", availability="Available")
    )
    for index, code in enumerate(ids[-3:]):
        clinic.save_appointment(
            dict(
                patient_id=code,
                doctor_id=doctor,
                date=str(today + timedelta(days=1)),
                time=f"{10 + index}:00",
                status="Scheduled",
                reason="Checkup",
            )
        )
    clinic.save_medical(
        dict(
            patient_id=ids[-1],
            doctor_id=doctor,
            visit=str(today),
            diagnosis="Routine checkup",
            treatment="Follow-up scheduled",
            notes="Fictional record",
        )
    )
    clinic.save_bill(
        dict(patient_id=ids[-1], service="Consultation", total="350.00", paid="200", billed=str(today))
    )


def main():
    parser = argparse.ArgumentParser(
        description="Create a separate database containing fictional KERGA records."
    )
    parser.add_argument("database", type=Path, help="path to a new, separate kerga-demo.db")
    args = parser.parse_args()
    path = args.database.resolve()
    if path == DATABASE_PATH.resolve() or path.exists():
        parser.error("Choose a new database path outside the default data directory.")
    full_name = input("Demonstration administrator full name: ")
    username = input("Demonstration administrator username: ")
    password = getpass("Demonstration administrator password: ")
    confirmation = getpass("Confirm password: ")
    try:
        validate_account(full_name, username)
        validate_password(password, confirmation)
    except ValidationError as error:
        parser.error(str(error))
    path.parent.mkdir(parents=True, exist_ok=True)
    # Claim the target exclusively so a concurrent invocation cannot overwrite it.
    path.touch(exist_ok=False)
    database = Database(path)
    database.initialize()
    auth = AuthService(database)
    auth.setup_admin(full_name, username, password, confirmation)
    auth.login(username, password)
    populate(Clinic(database, auth))
    print(f"Created {len(FICTIONAL_PATIENTS)} fictional patient records in {path}.")


if __name__ == "__main__":
    main()
