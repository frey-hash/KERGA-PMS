"""Opt-in fictional records for a new, separate CarePoint database."""

import argparse
from getpass import getpass
from pathlib import Path

from auth import AuthService
from config import DATABASE_PATH
from database import Database
from operations import PatientService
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


def main():
    parser = argparse.ArgumentParser(description="Create a separate database containing fictional CarePoint records.")
    parser.add_argument("database", type=Path, help="path to a new, separate carepoint.db")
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
    patients = PatientService(database, auth)
    for index, record in enumerate(FICTIONAL_PATIENTS, start=1):
        patient_id, name, age, gender, blood_group, status, address = record
        patients.register({
            "patient_id": patient_id, "full_name": name, "age": age, "gender": gender,
            "blood_group": blood_group, "status": status, "address": address,
            "phone": f"090000{index:04d}",
        })
    print(f"Created {len(FICTIONAL_PATIENTS)} fictional patient records in {path}.")


if __name__ == "__main__":
    main()
