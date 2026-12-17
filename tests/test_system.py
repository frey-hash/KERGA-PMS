"""End-to-end service tests using a fresh database for each test."""

import csv
import secrets
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from auth import AccessDenied, AuthenticationError, AuthService
from config import ADMIN, RECEPTIONIST
from database import Database
from operations import PatientService
from patients import DuplicateReview
from reporting import ReportService
from validation import ValidationError


class KergaTests(unittest.TestCase):
    def setUp(self):
        fast = patch("auth.PASSWORD_ITERATIONS", 1000)
        fast.start()
        self.addCleanup(fast.stop)
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.directory = Path(sandbox.name)
        self.database = Database(self.directory / "kerga.db")
        self.database.initialize()
        self.auth = AuthService(self.database)
        self.patients = PatientService(self.database, self.auth)
        self.reports = ReportService(self.patients)
        self.admin_password = secrets.token_urlsafe(18)
        self.staff_password = secrets.token_urlsafe(18)

    def setup_admin(self, *, sign_in=True):
        self.auth.setup_admin("Kerga Owner", "Owner", self.admin_password, self.admin_password)
        if sign_in:
            return self.auth.login("OWNER", self.admin_password)

    def setup_staff(self, username="Desk.User"):
        self.auth.create_receptionist("Demo Receptionist", username, self.staff_password, self.staff_password)
        return self.auth.list_users(username)[0]

    def patient(self, patient_id="KRG-000001", **changes):
        fields = {
            "patient_id": patient_id,
            "full_name": "Selam Daba",
            "dob": str(date(date.today().year - 30, 1, 1)),
            "gender": "Female",
            "phone": "0912345678",
            "address": "Addis Ababa",
            "status": "Active",
        }
        if "age" in changes:
            years = int(changes.pop("age"))
            fields["dob"] = str(date(date.today().year - years, 1, 1))
        if patient_id in ("KRG-000002", "KRG-000003", "OLDER"):
            fields.update(
                full_name="Other Person" if patient_id == "KRG-000002" else "Third Person",
                phone="0912345679" if patient_id == "KRG-000002" else "0912345670",
            )
        fields.update(changes)
        return fields

    def test_successful_administrator_setup_salts_and_second_setup(self):
        self.assertTrue(self.auth.needs_setup())
        self.setup_admin(sign_in=False)
        self.assertFalse(self.auth.needs_setup())
        with self.assertRaises(AccessDenied):
            self.auth.setup_admin("Other Owner", "Other", self.admin_password, self.admin_password)
        with self.database.transaction() as connection:
            row = connection.execute("SELECT * FROM users").fetchone()
        self.assertEqual(row["role"], ADMIN)
        self.assertNotEqual(row["password_hash"], self.admin_password)
        self.assertEqual(len(bytes.fromhex(row["password_hash"])), 32)
        self.assertEqual(len(bytes.fromhex(row["password_salt"])), 32)
        self.assertEqual(row["password_iterations"], 1000)

    def test_setup_requires_long_matching_passwords(self):
        with self.assertRaisesRegex(ValidationError, "12 characters"):
            self.auth.setup_admin("Owner", "owner", "short", "short")
        with self.assertRaisesRegex(ValidationError, "do not match"):
            self.auth.setup_admin("Owner", "owner", self.admin_password, self.staff_password)
        self.assertTrue(self.auth.needs_setup())

    def test_successful_login_case_insensitive_and_logout(self):
        user = self.setup_admin()
        self.assertEqual(user.username, "owner")
        self.assertEqual(self.auth.current_user(), user)
        self.auth.logout()
        with self.assertRaises(AccessDenied):
            self.patients.search()

    def test_incorrect_password_rejected(self):
        self.setup_admin(sign_in=False)
        with self.assertRaises(AuthenticationError):
            self.auth.login("Owner", self.staff_password)

    def test_unknown_username_rejected(self):
        with self.assertRaises(AuthenticationError):
            self.auth.login("unknown", self.admin_password)

    def test_empty_credentials_rejected(self):
        for username, password in (("", ""), (" ", self.admin_password), ("Owner", " ")):
            with self.subTest(username=username):
                with self.assertRaises(ValidationError):
                    self.auth.login(username, password)

    def test_disabled_account_rejected_and_active_session_revoked(self):
        self.setup_admin()
        user = self.setup_staff()
        staff = AuthService(self.database)
        staff.login(user.username, self.staff_password)
        self.auth.set_account_status(user.user_id, "Inactive")
        with self.assertRaises(AccessDenied):
            PatientService(self.database, staff).search()
        with self.assertRaises(AuthenticationError):
            staff.login(user.username, self.staff_password)
        self.auth.set_account_status(user.user_id, "Active")
        self.assertEqual(staff.login(user.username, self.staff_password).role, RECEPTIONIST)

    def test_duplicate_username_rejected_case_insensitively(self):
        self.setup_admin()
        self.setup_staff()
        with self.assertRaisesRegex(ValidationError, "already in use"):
            self.setup_staff("DESK.USER")

    def test_last_active_administrator_cannot_be_deactivated(self):
        admin = self.setup_admin()
        with self.assertRaisesRegex(ValidationError, "last active"):
            self.auth.set_account_status(admin.user_id, "Inactive")
        self.assertEqual(self.auth.current_user().account_status, "Active")

    def test_receptionist_cannot_manage_staff_or_export(self):
        admin = self.setup_admin()
        staff = self.setup_staff()
        self.assertEqual(self.auth.login(staff.username, self.staff_password).role, RECEPTIONIST)
        actions = (
            lambda: self.auth.list_users(),
            lambda: self.auth.create_receptionist(
                "New Person", "new", self.staff_password, self.staff_password
            ),
            lambda: self.auth.update_user(admin.user_id, "New Name", "owner"),
            lambda: self.auth.reset_password(staff.user_id, self.staff_password, self.staff_password),
            lambda: self.auth.set_account_status(staff.user_id, "Inactive"),
            lambda: self.reports.export(self.directory / "records.csv"),
        )
        for action in actions:
            with self.assertRaises(AccessDenied):
                action()
        self.assertFalse((self.directory / "records.csv").exists())
        data = self.patient()
        data.pop("patient_id")
        code = self.patients.register(data)
        self.patients.update(code, self.patient(age=31))
        self.assertEqual(self.patients.search()[0]["age"], 31)
        self.assertEqual(self.reports.statistics()[0]["total"], 1)

    def test_admin_can_find_update_and_reset_staff(self):
        self.setup_admin()
        user = self.setup_staff()
        self.auth.update_user(user.user_id, "Lensa Daba", "front-desk")
        found = self.auth.list_users("LÉNSA")
        self.assertEqual(found, [])
        self.assertEqual(self.auth.list_users("LENSA")[0].username, "front-desk")
        new_password = secrets.token_urlsafe(18)
        self.auth.reset_password(user.user_id, new_password, new_password)
        with self.assertRaises(AuthenticationError):
            self.auth.login("front-desk", self.staff_password)
        self.assertEqual(self.auth.login("FRONT-DESK", new_password).full_name, "Lensa Daba")

    def test_successful_registration_normalizes_identifier_and_applies_defaults(self):
        admin = self.setup_admin()
        patient_id = self.patients.register(self.patient(" krg-000001 ", full_name="  Selam Daba  ", age="0"))
        result = self.patients.get(patient_id)
        self.assertEqual(
            (result["patient_id"], result["full_name"], result["age"]), ("KRG-000001", "Selam Daba", 0)
        )
        self.assertEqual(result["blood_group"], "Unknown")
        self.assertEqual(result["registered_date"], date.today().isoformat())
        with self.database.transaction() as connection:
            self.assertEqual(
                connection.execute("SELECT registered_by FROM patients").fetchone()[0], admin.user_id
            )

    def test_blank_required_patient_fields_are_rejected(self):
        self.setup_admin()
        for field in ("patient_id", "full_name", "dob", "gender", "phone", "address"):
            with self.subTest(field=field):
                data = self.patient()
                data[field] = " "
                with self.assertRaises(ValidationError):
                    self.patients.register(data)
        self.assertEqual(self.patients.search(), [])

    def test_duplicate_patient_id_rejected_but_names_and_phones_can_repeat(self):
        self.setup_admin()
        self.patients.register(self.patient())
        with self.assertRaisesRegex(ValidationError, "already exists"):
            self.patients.register(self.patient("  krg-000001 "))
        data = dict(self.patient(), patient_id="KRG-000002")
        with self.assertRaises(DuplicateReview) as warning:
            self.patients.register(data)
        self.patients.register(data, confirmed=warning.exception.ticket, reason="Identities verified")
        self.assertEqual(len(self.patients.search()), 2)

    def test_invalid_age_rejected_and_130_accepted(self):
        self.setup_admin()
        for age in ("-1", "1800-01-01", "2.5", "ten"):
            with self.subTest(age=age):
                with self.assertRaises(ValidationError):
                    self.patients.register(self.patient(dob=age))
        self.patients.register(self.patient(age=130))
        self.assertEqual(self.patients.get("KRG-000001")["age"], 130)

    def test_invalid_phone_rejection_and_valid_formatted_numbers(self):
        self.setup_admin()
        for phone in ("1234", "+254912345678", "09ABCDEFGHI"):
            with self.subTest(phone=phone):
                with self.assertRaisesRegex(ValidationError, "Ethiopian phone number"):
                    self.patients.register(self.patient(phone=phone))
        self.patients.register(self.patient(phone="+251 (91) 234-5678"))
        self.assertEqual(self.patients.get("KRG-000001")["phone"], "+251912345678")

    def test_search_id_name_phone_gender_and_status(self):
        self.setup_admin()
        self.patients.register(self.patient(full_name="Éden Daba", phone="+251912345678"))
        data = self.patient(
            "KRG-000002", full_name="Other Daba", gender="Male", status="Inactive", phone="0912345678"
        )
        with self.assertRaises(DuplicateReview) as warning:
            self.patients.register(data)
        self.patients.register(data, confirmed=warning.exception.ticket)
        self.assertEqual([row["patient_id"] for row in self.patients.search("krg-000001")], ["KRG-000001"])
        self.assertEqual([row["patient_id"] for row in self.patients.search("ÉDEN")], ["KRG-000001"])
        self.assertEqual(len(self.patients.search("09 1234 5678")), 2)
        self.assertEqual(len(self.patients.search("+251912345678")), 2)
        matches = self.patients.search("DABA", gender="Male", status="Inactive")
        self.assertEqual([row["patient_id"] for row in matches], ["KRG-000002"])

    def test_unsuccessful_search_and_sql_parameters(self):
        self.setup_admin()
        self.patients.register(self.patient())
        self.assertEqual(self.patients.search("missing"), [])
        self.assertEqual(self.patients.search("' OR 1=1 --"), [])
        self.assertEqual(self.patients.search("%"), [])

    def test_update_preserves_id_registration_date_and_author(self):
        admin = self.setup_admin()
        self.patients.register(self.patient())
        with self.database.transaction(write=True) as connection:
            connection.execute(
                "UPDATE patients SET registered = ? WHERE id = ?", ("2024-01-04", "KRG-000001")
            )
        self.patients.update("krg-000001", self.patient("OTHER", age=35, status="Inactive"))
        updated = self.patients.get("KRG-000001")
        self.assertEqual(
            (updated["patient_id"], updated["registered_date"], updated["age"], updated["status"]),
            ("KRG-000001", "2024-01-04", 35, "Inactive"),
        )
        with self.database.transaction() as connection:
            self.assertEqual(
                connection.execute("SELECT registered_by FROM patients").fetchone()[0], admin.user_id
            )

    def test_single_deletion(self):
        self.setup_admin()
        self.patients.register(self.patient())
        self.patients.register(self.patient("KRG-000002"))
        self.assertEqual(self.patients.delete(["KRG-000001"]), 1)
        self.assertEqual([row["patient_id"] for row in self.patients.search()], ["KRG-000002"])

    def test_multiple_deletion_leaves_unselected_patients(self):
        self.setup_admin()
        for identifier in ("KRG-000001", "KRG-000002", "KRG-000003"):
            self.patients.register(self.patient(identifier))
        self.assertEqual(self.patients.delete(["krg-000001", "KRG-000003"]), 2)
        self.assertEqual([row["patient_id"] for row in self.patients.search()], ["KRG-000002"])

    def test_bulk_deletion_rolls_back_stale_selection(self):
        self.setup_admin()
        self.patients.register(self.patient())
        with self.assertRaises(ValidationError):
            self.patients.delete(["KRG-000001", "MISSING"])
        self.assertEqual(len(self.patients.search()), 1)

    def test_unauthorized_deletion_rejected(self):
        self.setup_admin()
        user = self.setup_staff()
        self.patients.register(self.patient())
        self.auth.login(user.username, self.staff_password)
        with self.assertRaises(AccessDenied):
            self.patients.delete(["KRG-000001"])
        self.assertEqual(len(self.patients.search()), 1)

    def test_database_persists_after_reopening(self):
        self.setup_admin()
        self.patients.register(self.patient())
        reopened = Database(self.database.path)
        reopened.initialize()
        auth = AuthService(reopened)
        self.assertFalse(auth.needs_setup())
        auth.login("OWNER", self.admin_password)
        self.assertEqual(PatientService(reopened, auth).get("KRG-000001")["full_name"], "Selam Daba")

    def test_foreign_key_enforcement_on_new_connections(self):
        self.setup_admin()
        self.patients.register(self.patient())
        with self.assertRaises(sqlite3.IntegrityError):
            with self.database.transaction(write=True) as connection:
                connection.execute("UPDATE patients SET registered_by = ?", (999,))

    def test_dashboard_statistics_reflect_mutations_and_dates(self):
        self.setup_admin()
        self.assertEqual(self.patients.dashboard()[0]["total"], 0)
        self.patients.register(self.patient())
        self.patients.register(self.patient("KRG-000002", gender="Male", status="Inactive"))
        self.patients.register(self.patient("KRG-000003", gender="Other"))
        with self.database.transaction(write=True) as connection:
            connection.execute(
                "UPDATE patients SET registered = ? WHERE id = ?", ("2000-01-10", "KRG-000002")
            )
        stats, recent = self.patients.dashboard()
        self.assertEqual(
            {key: stats[key] for key in ("total", "male", "female", "other", "today", "active", "inactive")},
            {"total": 3, "male": 1, "female": 1, "other": 1, "today": 2, "active": 2, "inactive": 1},
        )
        self.assertEqual([row["patient_id"] for row in recent], ["KRG-000003", "KRG-000001", "KRG-000002"])
        self.patients.update("KRG-000003", self.patient("KRG-000003", gender="Female"))
        self.patients.delete(["KRG-000001"])
        self.assertEqual(self.patients.dashboard()[0]["female"], 1)

    def test_date_filtered_reports_age_groups_and_safe_csv_export(self):
        self.setup_admin()
        self.patients.register(self.patient("CSV-ID", address='=Example, "quoted"', age=12))
        self.patients.register(self.patient("OLDER", age=65))
        with self.database.transaction(write=True) as connection:
            connection.execute("UPDATE patients SET registered = ? WHERE id = ?", ("2024-01-05", "CSV-ID"))
        summary, daily = self.reports.statistics("2024-01-05", "2024-01-05")
        self.assertEqual(summary["total"], 1)
        self.assertEqual(summary["age_0_12"], 1)
        self.assertEqual(self.reports.statistics()[0]["age_60_plus"], 1)
        self.assertEqual(daily, [{"registered_date": "2024-01-05", "count": 1}])
        with self.assertRaises(ValidationError):
            self.reports.statistics("2024-01-06", "2024-01-05")
        target = self.directory / "report.csv"
        self.assertEqual(self.reports.export(target, "2024-01-05", "2024-01-05"), 1)
        with target.open(encoding="utf-8-sig", newline="") as handle:
            output = list(csv.DictReader(handle))
        self.assertEqual(output[0]["Address"], '\'=Example, "quoted"')
        self.assertEqual(output[0]["Patient ID"], "CSV-ID")
        self.assertEqual(len(output), 1)
