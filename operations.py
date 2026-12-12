"""Patient registration, search, updates, deletion and statistical queries."""

import sqlite3
from datetime import date

from config import GENDERS, STATUSES
from validation import ValidationError, compact_phone, normalize_patient_id, validate_patient

PATIENT_COLUMNS = (
    ("patient_id", "Patient ID", 105),
    ("full_name", "Full name", 160),
    ("age", "Age", 52),
    ("gender", "Gender", 80),
    ("phone", "Phone number", 130),
    ("address", "Address", 150),
    ("blood_group", "Blood group", 95),
    ("status", "Status", 85),
    ("registered_date", "Registration date", 135),
)
PATIENT_FIELDS = ", ".join(column[0] for column in PATIENT_COLUMNS)
AGE_GROUPS = ("0-12", "13-17", "18-39", "40-59", "60+")


class PatientService:
    """Apply input validation and authorization to patient operations."""

    def __init__(self, database, auth):
        self.database = database
        self.auth = auth

    def register(self, fields):
        with self.database.transaction(write=True) as connection:
            user = self.auth.require_user(connection)
            record = validate_patient(fields)
            record.update(registered_date=date.today().isoformat(), registered_by=user.user_id)
            try:
                connection.execute(
                    """INSERT INTO patients (patient_id, full_name, age, gender, phone, address,
                       blood_group, status, registered_date, registered_by)
                       VALUES (:patient_id, :full_name, :age, :gender, :phone, :address,
                       :blood_group, :status, :registered_date, :registered_by)""",
                    record,
                )
            except sqlite3.IntegrityError as error:
                if error.sqlite_errorname == "SQLITE_CONSTRAINT_PRIMARYKEY":
                    raise ValidationError("That patient ID already exists.") from error
                raise
            return record["patient_id"]

    def search(self, term="", *, gender=None, status=None):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            if gender is not None and gender not in GENDERS:
                raise ValidationError("Select a valid gender filter.")
            if status is not None and status not in STATUSES:
                raise ValidationError("Select a valid status filter.")
            term = term.strip()
            phone = compact_phone(term)
            # Search the stored phone and its equivalent local or international form.
            rows = connection.execute(
                f"""SELECT {PATIENT_FIELDS} FROM patients
                    WHERE (:term = '' OR instr(casefold(patient_id), :term) > 0
                        OR instr(casefold(full_name), :term) > 0
                        OR (:phone <> '' AND instr(phone, :phone) > 0)
                        OR (:phone <> '' AND instr(
                            CASE WHEN phone LIKE '+251%' THEN '0' || substr(phone, 5)
                                 ELSE '+251' || substr(phone, 2) END,
                            :phone
                        ) > 0))
                    AND (:gender IS NULL OR gender = :gender)
                    AND (:status IS NULL OR status = :status)
                    ORDER BY registered_date DESC, rowid DESC""",
                {"term": term.casefold(), "phone": phone, "gender": gender, "status": status},
            ).fetchall()
            return [dict(row) for row in rows]

    def get(self, patient_id):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            row = connection.execute(
                f"SELECT {PATIENT_FIELDS} FROM patients WHERE patient_id = ?",
                (normalize_patient_id(patient_id),),
            ).fetchone()
            if row is None:
                raise ValidationError("That patient record no longer exists.")
            return dict(row)

    def update(self, patient_id, fields):
        with self.database.transaction(write=True) as connection:
            self.auth.require_user(connection)
            patient_id = normalize_patient_id(patient_id)
            record = validate_patient(fields, patient_id=patient_id)
            result = connection.execute(
                """UPDATE patients SET full_name = :full_name, age = :age, gender = :gender,
                   phone = :phone, address = :address, blood_group = :blood_group, status = :status
                   WHERE patient_id = :patient_id""",
                record,
            )
            if result.rowcount != 1:
                raise ValidationError("That patient record no longer exists.")

    def delete(self, patient_ids):
        with self.database.transaction(write=True) as connection:
            self.auth.require_user(connection, admin_only=True)
            selected = list(dict.fromkeys(normalize_patient_id(value) for value in patient_ids))
            if not selected:
                raise ValidationError("Select at least one patient to delete.")
            result = connection.executemany("DELETE FROM patients WHERE patient_id = ?",
                                            [(value,) for value in selected])
            if result.rowcount != len(selected):
                raise ValidationError("The selection includes a record that no longer exists. Refresh and try again.")
            return result.rowcount

    def dashboard(self):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            stats = self._statistics(connection, None, None)
            recent = connection.execute(
                """SELECT patient_id, full_name, gender, status, registered_date
                   FROM patients ORDER BY registered_date DESC, rowid DESC LIMIT 7"""
            ).fetchall()
            return stats, [dict(row) for row in recent]

    def report(self, start, end):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            stats = self._statistics(connection, start, end)
            daily = connection.execute(
                """SELECT registered_date, COUNT(*) AS count FROM patients
                   WHERE (:start IS NULL OR registered_date >= :start)
                     AND (:end IS NULL OR registered_date <= :end)
                   GROUP BY registered_date ORDER BY registered_date DESC""",
                {"start": start, "end": end},
            ).fetchall()
            return stats, [dict(row) for row in daily]

    @staticmethod
    def _statistics(connection, start, end):
        row = connection.execute(
            """SELECT COUNT(*) AS total,
               COUNT(CASE WHEN gender = 'Male' THEN 1 END) AS male,
               COUNT(CASE WHEN gender = 'Female' THEN 1 END) AS female,
               COUNT(CASE WHEN gender = 'Other' THEN 1 END) AS other,
               COUNT(CASE WHEN status = 'Active' THEN 1 END) AS active,
               COUNT(CASE WHEN status = 'Inactive' THEN 1 END) AS inactive,
               COUNT(CASE WHEN registered_date = :today THEN 1 END) AS today,
               COUNT(CASE WHEN age <= 12 THEN 1 END) AS age_0_12,
               COUNT(CASE WHEN age BETWEEN 13 AND 17 THEN 1 END) AS age_13_17,
               COUNT(CASE WHEN age BETWEEN 18 AND 39 THEN 1 END) AS age_18_39,
               COUNT(CASE WHEN age BETWEEN 40 AND 59 THEN 1 END) AS age_40_59,
               COUNT(CASE WHEN age >= 60 THEN 1 END) AS age_60_plus
               FROM patients
               WHERE (:start IS NULL OR registered_date >= :start)
                 AND (:end IS NULL OR registered_date <= :end)""",
            {"today": date.today().isoformat(), "start": start, "end": end},
        ).fetchone()
        return dict(row)

    def export_rows(self, start, end):
        with self.database.transaction() as connection:
            self.auth.require_user(connection, admin_only=True)
            return connection.execute(
                f"""SELECT {PATIENT_FIELDS} FROM patients
                    WHERE (:start IS NULL OR registered_date >= :start)
                      AND (:end IS NULL OR registered_date <= :end)
                    ORDER BY registered_date DESC, rowid DESC""",
                {"start": start, "end": end},
            ).fetchall()
