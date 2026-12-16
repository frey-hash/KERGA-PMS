"""Independent checks for migration, new clinic services, roles and recovery."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from unittest.mock import patch

import auth
import filters
from analytics import CLINICAL, FINANCE
from database import Database, SessionExpired
from migration import install_base
from operations import PatientService
from reporting import ReportService
from tests.test_clinic import DOC, PASS, PERSON, TOMORROW, Base
from validation import ActionReview, Invalid

TODAY = str(date.today())
YESTERDAY = str(date.today() - timedelta(days=1))


class ExpandedTests(Base):
    def setUp(self):
        super().setUp()
        self.patient = self.register()
        self.doctor = self.s.save_doctor(DOC)
        self.booking = dict(
            patient_id=self.patient, doctor_id=self.doctor, date=TOMORROW, time="08:00", status="Scheduled"
        )
        self.visit = dict(
            patient_id=self.patient,
            doctor_id=self.doctor,
            visit=TODAY,
            symptoms="Fictional sample",
            diagnosis="Example",
            treatment="Line A\nLine B",
            medication="Not Prescribed",
        )
        self.bill = dict(patient_id=self.patient, billed=YESTERDAY, service="Test service", total="25.09")

    def test_doctor_shared_phone_and_schedule_warning(self):
        data = dict(DOC, name="Another Doctor")
        with self.assertRaises(ActionReview) as caught:
            self.s.save_doctor(data)
        second = self.s.save_doctor(data, confirmed=caught.exception.ticket)
        self.assertNotEqual(second, self.doctor)
        self.s.save_appointment(self.booking)
        row = self.s.find("doctors", self.doctor)
        with self.assertRaisesRegex(ActionReview, "upcoming") as warning:
            self.s.save_doctor(dict(row, availability="On Leave"), row)
        self.s.save_doctor(dict(row, availability="On Leave"), row, confirmed=warning.exception.ticket)
        self.assertEqual(self.s.overview()[0]["upcoming"], 1)
        self.assertRaises(Invalid, self.s.save_appointment, dict(self.booking, time="10:00"))
        self.assertRaises(Invalid, self.s.delete, "doctors", self.s.rows("doctors"))
        self.assertEqual(len(self.s.rows("doctors")), 2)

    def test_doctor_phone_can_match_patient(self):
        code = self.s.save_doctor(dict(DOC, name="Third Doctor", phone=PERSON["phone"]))
        self.assertEqual(self.s.find("doctors", code)["registrar"], "Admin One")

    def test_medical_fields_safe_history(self):
        for key in ("symptoms", "treatment", "diagnosis", "medication", "doctor_id", "patient_id"):
            self.assertRaises(Invalid, self.s.save_medical, dict(self.visit, **{key: ""}))
        self.assertRaises(Invalid, self.s.save_medical, dict(self.visit, visit=TOMORROW))
        first = self.s.save_medical(self.visit)
        self.assertRaisesRegex(Invalid, "already", self.s.save_medical, self.visit)
        data = dict(self.visit, symptoms="Second encounter")
        with self.assertRaises(ActionReview) as review:
            self.s.save_medical(data)
        self.s.save_medical(data, confirmed=review.exception.ticket)
        self.assertEqual(len(self.s.rows("medical", self.patient)), 2)
        self.assertEqual(self.s.find("medical", first)["treatment"], "Line A\nLine B")
        self.assertNotIn("Fictional sample", str(self.s.rows("logs")))

    def test_linked_appointment_consistency(self):
        other = self.other()
        code = self.s.save_appointment(self.booking)
        self.assertRaises(
            Invalid, self.s.save_medical, dict(self.visit, appointment_id=code, patient_id=other)
        )
        self.assertRaises(Invalid, self.s.save_bill, dict(self.bill, appointment_id=code, patient_id=other))
        self.s.save_bill(dict(self.bill, appointment_id=code))
        self.assertRaises(
            Invalid,
            self.s.save_appointment,
            dict(self.booking, patient_id=other),
            self.s.find("appointments", code),
        )

    def test_ledger_status_and_immutability(self):
        code = self.s.save_bill(self.bill)
        first = self.s.find("bills", code)
        self.s.pay(first, "0.09", "Cash", YESTERDAY)
        self.assertRaises(Invalid, self.s.pay, first, "0.09", "Cash", TODAY)
        partial = self.s.find("bills", code)
        self.assertEqual(partial["status"], "Partially Paid")
        self.assertRaises(Invalid, self.s.save_bill, dict(self.bill, paid="9"), partial)
        self.assertRaises(Invalid, self.s.cancel_bill, partial)
        self.assertRaises(Invalid, self.s.delete, "bills", [partial])
        for amount, method, day in [
            ("0", "Cash", TODAY),
            ("100", "Cash", TODAY),
            ("5", "Bad", TODAY),
            ("5", "Cash", TOMORROW),
            ("1", "Cash", "2000-01-01"),
        ]:
            self.assertRaises(Invalid, self.s.pay, partial, amount, method, day)
        self.s.pay(partial, "25", "Bank Transfer", TODAY)
        self.assertEqual(self.s.find("bills", code)["status"], "Paid")
        self.assertEqual([r["amount"] for r in self.s.history(code)], ["0.09", "25.00"])
        self.assertEqual(self.s.overview()[0]["owing"], "0.00")

    def test_rollback_and_cancellation(self):
        self.assertRaises(Invalid, self.s.save_bill, dict(self.bill, paid="1"))
        self.assertFalse(self.s.rows("bills"))
        code = self.s.save_bill(self.bill)
        self.assertEqual(code, "BIL-000001")
        self.s.cancel_bill(self.s.find("bills", code))
        bill = self.s.find("bills", code)
        self.assertEqual((bill["status"], bill["balance"]), ("Cancelled", "0.00"))
        self.assertRaises(Invalid, self.s.pay, bill, "1", "Cash", TODAY)
        self.assertEqual(self.s.overview()[0]["charged"], "0.00")

    def test_simultaneous_payments(self):
        bill = self.s.find("bills", self.s.save_bill(self.bill))

        def attempt(_):
            try:
                self.s.pay(bill, "20", "Cash", TODAY)
                return True
            except Invalid:
                return False

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(attempt, range(2)), [True, False])
        self.assertEqual(len(self.s.history(bill["id"])), 1)

    def test_grouped_dates_and_export(self):
        self.s.save_bill(dict(self.bill, paid="10.09", method="Mobile Payment", paid_on=TODAY))
        self.s.save_medical(self.visit)
        self.s.save_appointment(self.booking)
        for title in self.s.report_names():
            self.s.grouped(title)
            self.assertRaises(Invalid, self.s.grouped, title, TODAY, YESTERDAY)
        self.assertEqual(self.s.grouped("Receipts by payment date", TODAY, TODAY)[1], "10.09")
        self.assertEqual(self.s.grouped("Charges by bill date", TODAY, TODAY)[1], "0.00")
        self.assertEqual(self.s.grouped("Outstanding by bill date", YESTERDAY, YESTERDAY)[1], "15.00")
        dest = self.dir / "report.csv"
        ReportService(PatientService(self.db, self.s.auth)).export_group(dest, "Receipts by service")
        self.assertIn("10.09", dest.read_text())
        self.assertEqual(self.s.rows("logs")[0]["module"], "Reports")

    def test_reception_permissions_and_timeout(self):
        r = self.receptionist()
        self.assertEqual(r.timeout(), 5)
        self.s.set_timeout(15)
        self.assertEqual(r.timeout(), 15)
        self.assertRaises(Invalid, self.s.set_timeout, 2)
        self.assertRaises(Invalid, r.set_timeout, 5)
        self.assertRaises(Invalid, r.restore, self.db.path, PASS, confirmed=True)
        self.assertRaises(Invalid, r.backup, self.dir / "bad.db")
        bill = r.find("bills", r.save_bill(self.bill))
        self.assertRaises(Invalid, r.cancel_bill, bill)
        r.pay(bill, "5", "Cash", TODAY)
        for title in list(FINANCE) + list(CLINICAL):
            self.assertRaises(Invalid, r.grouped, title)
        self.assertNotIn("visits", r.overview()[0])
        self.assertNotIn("owing", r.overview()[0])

    def test_filter_actor_module_and_date(self):
        row = self.s.rows("logs")[0]
        self.assertTrue(filters.accepts("logs", row, {"username": "ADM", "module": "doctor", "from": TODAY}))
        self.assertFalse(filters.accepts("logs", row, {"to": YESTERDAY}))
        self.assertTrue(filters.accepts("doctors", self.s.rows("doctors")[0], {"specialty": "PED"}))

    def test_failed_login_is_generic_and_audited(self):
        responses = []
        for username in ("admin", "nonexistent"):
            with self.assertRaises(auth.AuthenticationError) as exc:
                auth.authenticate(self.db, username, "incorrect")
            responses.append(str(exc.exception))
        self.assertEqual(responses[0], responses[1])
        self.assertTrue(all(row["result"] == "Failure" for row in self.s.rows("logs")[:2]))

    def test_change_own_password_revokes_sessions(self):
        r = self.receptionist()
        other = auth.authenticate(self.db, "staff", PASS)
        self.assertRaises(Invalid, r.auth.change_password, "wrong", PASS, PASS)
        r.auth.change_password(PASS, PASS + "!", PASS + "!")
        self.assertRaises(SessionExpired, other.rows, "patients")
        self.assertTrue(auth.authenticate(self.db, "staff", PASS + "!"))

    def test_backup_restore_and_safety_copy(self):
        other = auth.authenticate(self.db, "admin", PASS)
        backup = self.dir / "copy.db"
        self.s.backup(backup)
        self.other()
        self.assertRaises(Invalid, self.s.restore, backup, PASS)
        self.assertRaises(Invalid, self.s.restore, backup, "wrong", confirmed=True)
        self.assertEqual(len(self.s.rows("patients")), 2)
        safety = self.s.restore(backup, PASS, confirmed=True)
        self.assertRaises(SessionExpired, other.rows, "patients")
        self.assertRaises(SessionExpired, self.s.rows, "patients")
        self.assertEqual(len(auth.authenticate(Database(safety), "admin", PASS).rows("patients")), 2)
        restored = auth.authenticate(self.db, "admin", PASS)
        self.assertEqual(len(restored.rows("patients")), 1)
        self.assertIn("Database restored", str(restored.rows("logs")))

    def test_wrong_schema_no_admin_or_inconsistent_backup(self):
        self.s.save_bill(self.bill)
        for i, sql in enumerate(
            [
                "CREATE TABLE extra(id)",
                "UPDATE users SET account_status='Inactive'",
                "PRAGMA user_version=9",
                "UPDATE bills SET paid=2",
            ]
        ):
            path = self.dir / f"bad{i}.db"
            self.s.backup(path)
            with sqlite3.connect(path) as db:
                db.execute(sql)
            db.close()
            self.assertRaises(Invalid, self.s.restore, path, PASS, confirmed=True)
            self.assertEqual(len(self.s.rows("patients")), 1)

    def test_restore_failure_rolls_back(self):
        backup = self.dir / "backup.db"
        self.s.backup(backup)
        self.other()
        with patch("recovery.log", side_effect=sqlite3.OperationalError):
            self.assertRaises(sqlite3.OperationalError, self.s.restore, backup, PASS, confirmed=True)
        self.assertEqual(len(self.s.rows("patients")), 2)

    def test_previous_version_preserves_payments_and_sequences(self):
        path = self.dir / "v1.db"
        with self.db.transaction() as src, sqlite3.connect(path) as db:
            install_base(db, set())
            db.execute(
                "INSERT INTO users VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                tuple(src.execute("SELECT * FROM users").fetchone()),
            )
            db.execute(
                "INSERT INTO patients SELECT ?,?,?,?,?,?,?,?,?,?,?,?,?,?",
                tuple(src.execute("SELECT * FROM patients").fetchone()),
            )
            db.execute(
                "INSERT INTO bills VALUES('BIL-000031','KRG-000001','Visit',?,1400,250,1,?,?,1)",
                (TODAY, TODAY, TODAY),
            )
        db.close()
        new = Database(path)
        new.initialize()
        service = auth.authenticate(new, "admin", PASS)
        event = service.history("BIL-000031")[0]
        self.assertEqual((event["amount"], event["method"], event["paid_on"]), ("2.50", None, None))
        self.assertEqual(service.save_bill(self.bill), "BIL-000032")
        self.assertEqual(len(list(self.dir.glob("v1.db*.bak"))), 1)

    def test_conflicting_database_names(self):
        (self.dir / "data").mkdir()
        legacy = self.dir / "data" / "carepoint.db"
        current = legacy.with_name("kerga.db")
        legacy.touch()
        current.touch()
        with patch("config.PROJECT_DIR", self.dir), patch("config.LEGACY_PATH", legacy):
            self.assertRaisesRegex(Invalid, "Both", Database)
        self.assertEqual(current.stat().st_size + legacy.stat().st_size, 0)


class ClassroomTests(Base):
    def setUp(self):
        super().setUp()
        self.demo = Database(self.dir / "class.db", demo=True)
        auth.setup(self.demo, "Demo Instructor", "demo", PASS, PASS)
        self.classroom = auth.authenticate(self.demo, "demo", PASS)

    def test_clean_install_starts_demo_and_preserves_explicit_paths(self):
        with (
            patch("config.PROJECT_DIR", self.dir),
            patch("config.LEGACY_PATH", self.dir / "data" / "carepoint.db"),
        ):
            self.assertTrue(Database().is_demo)
            standard = Database(self.dir / "data" / "kerga.db")
            self.assertFalse(Database().is_demo)
            self.assertEqual(Database().path, standard.path)
            self.assertRaises(Invalid, Database, standard.path, demo=True)

    def test_samples_edit_restart_clear_reset(self):
        from samples import reset_demo

        demo = self.classroom
        self.assertEqual(
            [len(demo.rows(t)) for t in ("patients", "doctors", "appointments", "medical", "bills")],
            [24, 6, 14, 6, 6],
        )
        patient = demo.rows("patients")[0]
        demo.save_patient(dict(patient, name="Demo Student"), patient)
        other = auth.authenticate(Database(self.demo.path), "demo", PASS)
        self.assertEqual(other.find("patients", patient["id"])["name"], "Demo Student")
        self.assertRaises(Invalid, reset_demo, demo)
        safety = reset_demo(demo, confirmed=True, clear=True)
        self.assertTrue(safety.is_file())
        fresh = auth.authenticate(Database(self.demo.path), "demo", PASS)
        self.assertEqual(fresh.rows("patients"), [])
        reset_demo(fresh, confirmed=True)
        self.assertEqual(len(fresh.rows("patients")), 24)
        self.assertNotIn("Demo Student", str(fresh.rows("patients")))
        self.assertNotIn(patient["id"], [p["id"] for p in fresh.rows("patients")])
        self.assertEqual(fresh.overview()[0]["received"], "1100.00")

    def test_demo_isolation_permissions_and_rollback(self):
        from samples import reset_demo
        from team import assignments, save_assignments

        demo = self.classroom
        demo.auth.create_receptionist("Demo Desk", "desk", PASS, PASS)
        desk = auth.authenticate(self.demo, "desk", PASS)
        self.assertRaises(Invalid, reset_demo, desk, confirmed=True)
        self.assertRaises(Invalid, save_assignments, desk, assignments(demo))
        self.assertRaises(Invalid, reset_demo, self.s, confirmed=True)
        self.register()
        backup = self.dir / "backup.db"
        demo.backup(backup)
        self.assertRaises(Invalid, self.s.restore, backup, PASS, confirmed=True)
        self.assertEqual(len(self.s.rows("patients")), 1)
        with patch("samples.seed", side_effect=Invalid("test rollback")):
            self.assertRaises(Invalid, reset_demo, demo, confirmed=True)
        self.assertEqual(len(demo.rows("patients")), 24)
