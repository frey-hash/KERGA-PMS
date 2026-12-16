"""Patient registration, search, updates, deletion and statistical queries."""

from datetime import date

from clinic import Clinic
from config import GENDERS, STATUSES
from validation import ValidationError, compact_phone, key, normalize_patient_id

PATIENT_COLUMNS = (
    ("patient_id", "Patient ID", 105),
    ("full_name", "Full name", 160),
    ("dob", "Date of birth", 110),
    ("age", "Age", 52),
    ("gender", "Gender", 80),
    ("phone", "Phone number", 130),
    ("address", "Address", 150),
    ("blood_group", "Blood group", 95),
    ("status", "Status", 85),
    ("registered_date", "Registration date", 135),
)
PATIENT_FIELDS = """patient_id,full_name,dob,coalesce(age,'Unknown') age,gender,phone,address,
                     blood_group,status,registered_date"""
AGE_GROUPS = ("0-12", "13-17", "18-39", "40-59", "60+")


class PatientService:
    """Apply input validation and authorization to patient operations."""

    def __init__(self, database, auth):
        self.database = database
        self.auth = auth

    def clinic(self):
        return Clinic(self.database, self.auth)

    def register(self, fields, **approval):
        data = dict(
            fields,
            name=fields.get("full_name"),
            blood=fields.get("blood_group") or "Unknown",
            status=fields.get("status", "Active"),
        )
        explicit = normalize_patient_id(fields["patient_id"]) if "patient_id" in fields else None
        return self.clinic().save_patient(data, explicit=explicit, **approval)

    def search(self, term="", *, gender=None, status=None):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            if gender is not None and gender not in GENDERS:
                raise ValidationError("Select a valid gender filter.")
            if status is not None and status not in STATUSES:
                raise ValidationError("Select a valid status filter.")
            term = key(term)
            from validation import phone as normalize_phone

            try:
                phone = normalize_phone(term)
            except ValidationError:
                phone = compact_phone(term)
            # Search the stored phone and its equivalent local or international form.
            rows = connection.execute(
                f"""SELECT {PATIENT_FIELDS} FROM patient_report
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
                    ORDER BY registered_date DESC, sequence DESC""",
                {"term": term.casefold(), "phone": phone, "gender": gender, "status": status},
            ).fetchall()
            return [dict(row) for row in rows]

    def get(self, patient_id):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            row = connection.execute(
                f"SELECT {PATIENT_FIELDS} FROM patient_report WHERE patient_id = ?",
                (normalize_patient_id(patient_id),),
            ).fetchone()
            if row is None:
                raise ValidationError("That patient record no longer exists.")
            return dict(row)

    def update(self, patient_id, fields, **approval):
        clinic = self.clinic()
        original = clinic.find("patients", normalize_patient_id(patient_id))
        data = dict(
            fields,
            name=fields.get("full_name"),
            blood=fields.get("blood_group") or "Unknown",
            status=fields.get("status", "Active"),
        )
        return clinic.save_patient(data, original, **approval)

    def delete(self, patient_ids):
        with self.database.transaction(write=True) as connection:
            self.auth.require_user(connection, admin_only=True)
            selected = list(dict.fromkeys(normalize_patient_id(value) for value in patient_ids))
            if not selected:
                raise ValidationError("Select at least one patient to delete.")
            result = connection.executemany(
                "DELETE FROM patients WHERE id = ?", [(value,) for value in selected]
            )
            if result.rowcount != len(selected):
                raise ValidationError(
                    "The selection includes a record that no longer exists. Refresh and try again."
                )
            from database import log

            for code in selected:
                log(connection, self.auth.require_user(connection).user_id, "Deleted patient", code)
            return result.rowcount

    def dashboard(self):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            stats = self._statistics(connection, None, None)
            recent = connection.execute(
                """SELECT patient_id, full_name, coalesce(age, 'Unknown') age, gender, status, registered_date
                   FROM patient_report ORDER BY registered_date DESC, sequence DESC LIMIT 7"""
            ).fetchall()
            return stats, [dict(row) for row in recent]

    def report(self, start, end):
        with self.database.transaction() as connection:
            self.auth.require_user(connection)
            stats = self._statistics(connection, start, end)
            daily = connection.execute(
                """SELECT registered_date, COUNT(*) AS count FROM patient_report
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
               COUNT(CASE WHEN age >= 60 THEN 1 END) AS age_60_plus,
               COUNT(CASE WHEN age IS NULL THEN 1 END) AS age_unknown
               FROM patient_report
               WHERE (:start IS NULL OR registered_date >= :start)
                 AND (:end IS NULL OR registered_date <= :end)""",
            {"today": date.today().isoformat(), "start": start, "end": end},
        ).fetchone()
        return dict(row)

    def export_rows(self, start, end):
        with self.database.transaction() as connection:
            self.auth.require_user(connection, admin_only=True)
            return connection.execute(
                f"""SELECT {PATIENT_FIELDS} FROM patient_report
                    WHERE (:start IS NULL OR registered_date >= :start)
                      AND (:end IS NULL OR registered_date <= :end)
                    ORDER BY registered_date DESC, sequence DESC""",
                {"start": start, "end": end},
            ).fetchall()
