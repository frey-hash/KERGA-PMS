import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import auth
from clinic import matches
from database import Database, SessionExpired
from operations import PatientService
from patients import DuplicateReview
from validation import Invalid, age, cents, phone

PASS = "local testing only"
PERSON = dict(
    name="Almaz Bekele",
    dob="2000-02-29",
    gender="Female",
    address="Addis Ababa",
    status="Active",
    blood="Unknown",
    phone="0912 345 678",
)
DOC = dict(name="Dawit Ali", phone="0711223344", availability="Available", specialty="Pediatrics")
TOMORROW = str(date.today() + timedelta(days=1))


class ValidationTests(unittest.TestCase):
    def test_local_and_international(self):
        for prefix in ("7", "9"):
            for number in (
                "0" + prefix + "12345678",
                "+251 " + prefix + "12 345 678",
                "(0" + prefix + "12) 345-678",
            ):
                self.assertEqual(phone(number), "+251" + prefix + "12345678")

    def test_invalid_phones(self):
        for n in ("", "0912xx1234", "+2510912345678", "111", "0812345678"):
            self.assertRaises(Invalid, phone, n)

    def test_calendar(self):
        self.assertEqual(age("2000-02-29", date(2025, 2, 28)), 24)
        self.assertEqual(age("2000-02-29", date(2025, 3, 1)), 25)
        self.assertEqual(age(str(date.today())), 0)
        self.assertEqual(age(None), "Unknown")
        for bad in ("2023-02-29", "1800-01-01", TOMORROW, "01/01/2000", "20200101"):
            self.assertRaises(Invalid, age, bad)

    def test_exact_money(self):
        self.assertEqual(cents("0.29"), 29)
        for bad in ("1.111", "-1", "NaN", "1e6", "0,00"):
            self.assertRaises(Invalid, cents, bad)


class Base(unittest.TestCase):
    def setUp(self):
        # Use a low test cost only in this isolated test process.
        reduced = patch("auth.PASSWORD_ITERATIONS", 1000)
        reduced.start()
        self.addCleanup(reduced.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.db = Database(self.dir / "test.sqlite")
        auth.setup(self.db, "Admin One", "admin", PASS, PASS)
        self.s = auth.authenticate(self.db, "ADMIN", PASS)

    def register(self, **kw):
        return self.s.save_patient(dict(PERSON, **kw))

    def other(self):
        return self.register(name="Biniam Taye", phone="0712345678")

    def warn(self, data, **kw):
        with self.assertRaises(DuplicateReview) as caught:
            self.s.save_patient(data, **kw)
        return caught.exception

    def receptionist(self):
        self.s.auth.create_receptionist("Staff Member", "staff", PASS, PASS)
        return auth.authenticate(self.db, "staff", PASS)


class AccountTests(Base):
    def test_setup_once(self):
        self.assertFalse(auth.needs_setup(self.db))
        self.assertRaises(auth.AccessDenied, auth.setup, self.db, "New", "new", PASS, PASS)
        self.assertRaises(Invalid, auth.setup, self.db, "New", "new", "short", "short")

    def test_no_plaintext(self):
        self.assertNotIn(PASS.encode(), self.db.path.read_bytes())
        self.assertNotIn("digest", self.s.rows("staff")[0])

    def test_lockout(self):
        for i in range(5):
            self.assertRaises(auth.AuthenticationError, auth.authenticate, self.db, "admin", "bad")
        with self.assertRaisesRegex(auth.AuthenticationError, "attempts"):
            auth.authenticate(self.db, "admin", PASS)

    def test_reception_limits(self):
        r = self.receptionist()
        for page in ("medical", "logs", "staff"):
            self.assertRaises(Invalid, r.rows, page)
        self.assertRaises(Invalid, r.save_doctor, DOC)
        self.assertRaises(Invalid, r.change_duration, 55)
        r.save_patient(PERSON)
        self.assertRaises(Invalid, r.delete, "patients", r.rows("patients"))

    def test_revocation(self):
        r = self.receptionist()
        staff = self.s.find("staff", r.actor)
        self.s.auth.set_account_status(staff["id"], "Inactive")
        self.assertRaises(SessionExpired, r.rows, "patients")
        self.assertRaises(auth.AuthenticationError, auth.authenticate, self.db, "staff", PASS)

    def test_logout(self):
        self.s.logout()
        self.assertRaises(SessionExpired, self.s.rows, "patients")

    def test_backup(self):
        self.register()
        target = self.dir / "backup.db"
        self.s.backup(target)
        self.assertRaises(FileExistsError, self.s.backup, target)
        self.assertEqual(len(auth.authenticate(Database(target), "admin", PASS).rows("patients")), 1)


class PatientTests(Base):
    def test_required(self):
        for k in PERSON:
            self.assertRaises(Invalid, self.register, **{k: ""})

    def test_ethiopic(self):
        self.register(name="  ሰላም   አበበ  ")
        self.assertEqual(self.s.rows("patients")[0]["name"], "ሰላም አበበ")

    def test_matching_phone_cancel(self):
        self.register()
        warning = self.warn(dict(PERSON, name="New Name", phone="+251912345678"))
        self.assertEqual(warning.level, 2)
        self.assertEqual(len(self.s.rows("patients")), 1)
        self.assertTrue(matches(self.s.rows("patients")[0], "(0912) 345-678"))

    def test_shared_phone_and_unchanged_update(self):
        self.register()
        family = dict(PERSON, name="Another Name")
        code = self.s.save_patient(family, confirmed=self.warn(family).ticket)
        old = self.s.find("patients", code)
        self.s.save_patient(dict(old, address="Another city"), old)
        self.assertEqual(len(self.s.rows("patients")), 2)

    def test_potential(self):
        self.register()
        for data in (dict(PERSON, phone="0799999999"), dict(PERSON, dob="1990-12-01")):
            self.assertEqual(self.warn(data).level, 3)

    def test_name_only(self):
        self.register()
        self.register(phone="0799999999", dob="1990-12-01")

    def test_high_override_and_log(self):
        p = self.register()
        data = dict(PERSON, name="ALMAZ   bekele")
        warning = self.warn(data)
        self.assertEqual(warning.level, 4)
        self.assertRaisesRegex(Invalid, "reason", self.s.save_patient, data, confirmed=warning.ticket)
        code = self.s.save_patient(data, confirmed=warning.ticket, reason="Identity checked")
        log = self.s.rows("logs")[0]
        self.assertEqual((log["target"], log["actor"]), (code, self.s.actor))
        self.assertIn(p, log["detail"])
        self.assertIn("Identity checked", log["detail"])
        self.assertNotIn("Almaz", str(log))

    def test_exclude_self(self):
        row = self.s.find("patients", self.register())
        self.s.save_patient(dict(row, address="Updated"), row)
        self.assertRaisesRegex(Invalid, "changed", self.s.save_patient, row, row)

    def test_changed_patient_match(self):
        self.register()
        row = self.s.find("patients", self.other())
        self.assertEqual(self.warn(PERSON, original=row).level, 4)

    def test_new_match_requires_review(self):
        self.register()
        w = self.warn(PERSON)
        new = dict(PERSON, name="New")
        self.s.save_patient(new, confirmed=self.warn(new).ticket)
        w2 = self.warn(PERSON, confirmed=w.ticket, reason="Verified")
        self.assertEqual(len(w2.rows), 2)
        self.assertEqual(w2.level, 4)

    def test_never_reuse(self):
        self.assertEqual(self.register(), "KRG-000001")
        self.s.delete("patients", self.s.rows("patients"))
        self.assertEqual(self.register(), "KRG-000002")

    def test_concurrency(self):
        def book(_):
            try:
                return self.register()
            except DuplicateReview:
                return "warned"

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(book, range(2)), ["KRG-000001", "warned"])

    def test_parallel_unique_ids(self):
        with ThreadPoolExecutor(6) as pool:
            codes = list(
                pool.map(lambda i: self.register(phone=f"091234567{i}", dob=f"200{i}-01-01"), range(6))
            )
        self.assertEqual(len(set(codes)), 6)


class MigrationTests(Base):
    def legacy(self, records, unique=""):
        path = self.dir / "old.db"
        with self.db.transaction() as source:
            user = source.execute("SELECT * FROM users").fetchone()
        db = sqlite3.connect(path)
        db.executescript(
            (Path(__file__).parent / "legacy_schema.sql")
            .read_text()
            .replace("phone TEXT NOT NULL", "phone TEXT NOT NULL " + unique)
        )
        db.execute("INSERT INTO users VALUES(?,?,?,?,?,?,?,?,?)", tuple(user)[:9])
        for code, name, years, number in records:
            db.execute(
                "INSERT INTO patients VALUES(?,?,?,'Female',?,'Bole','A+','Active','2020-01-10',1)",
                (code, name, years, number),
            )
        db.commit()
        db.close()
        return path

    def test_preserve_legacy(self):
        path = self.legacy(
            [
                ("P100", "Almaz Bekele", 40, "0912345678"),
                ("KRG-000085", "B", 22, "+251912345678"),
                ("P3", "C", 18, "bad"),
            ],
            "UNIQUE",
        )
        with sqlite3.connect(path) as con:
            before = list(con.iterdump())
        con.close()
        self.s = auth.authenticate(Database(path), "admin", PASS)
        backup = next(self.dir.glob("*.bak"))
        with sqlite3.connect(backup) as con:
            self.assertEqual(list(con.iterdump()), before)
        con.close()
        records = self.s.rows("patients")
        self.assertEqual(records[1]["phone"], records[2]["phone"])
        self.assertEqual(records[0]["phone_review"], 1)
        self.assertEqual(records[2]["legacy_age"], "40")
        self.assertEqual(records[2]["registrar"], "Admin One")
        self.assertEqual(records[2]["registered"], "2020-01-10")
        self.assertEqual(PatientService(self.s.database, self.s.auth).dashboard()[0]["age_unknown"], 3)
        self.assertEqual(self.warn(PERSON).level, 3)
        self.assertEqual(self.other(), "KRG-000086")
        self.s.save_patient(dict(PERSON, name="New Name", phone="0977777777"), records[0])
        self.assertEqual(self.s.find("patients", "P3")["review"], "Complete")

    def test_duplicate_id(self):
        self.s.save_patient(PERSON, explicit="Old")
        self.assertRaisesRegex(Invalid, "this ID already exists", self.s.save_patient, PERSON, explicit="old")

    def test_same_number(self):
        path = self.legacy([("Old", "A", 12, "0912345678"), ("Old2", "B", 2, "0912345678")])
        self.assertEqual(len(auth.authenticate(Database(path), "admin", PASS).rows("patients")), 2)


class SchedulingTests(Base):
    def setUp(self):
        super().setUp()
        self.booking = dict(
            date=TOMORROW,
            time="09:00",
            status="Scheduled",
            doctor_id=self.s.save_doctor(DOC),
            patient_id=self.register(),
        )
        self.second = self.s.save_doctor(dict(DOC, name="New Doctor", phone="0711223345"))

    def book(self, **kw):
        return self.s.save_appointment(dict(self.booking, **kw))

    def test_patient_and_doctor_conflicts(self):
        self.book()
        self.assertRaisesRegex(Invalid, "doctor", self.book, time="08:59", patient_id=self.other())
        self.assertRaisesRegex(Invalid, "patient", self.book, time="09:29", doctor_id=self.second)
        self.assertRaises(Invalid, self.book)
        self.book(time="09:30")

    def test_past_invalid_missing(self):
        for kwargs in (
            dict(time="9:45"),
            dict(date="2011-01-01"),
            dict(doctor_id="unknown"),
            dict(patient_id=""),
            dict(time="24:00"),
            dict(status="Completed"),
        ):
            self.assertRaises(Invalid, self.book, **kwargs)

    def test_unavailable(self):
        doc = self.s.find("doctors", self.second)
        self.s.save_doctor(dict(doc, availability="Inactive"), doc)
        self.assertRaises(Invalid, self.book, doctor_id=self.second)

    def test_status(self):
        row = self.s.find("appointments", self.book())
        for status in ("Confirmed", "Cancelled"):
            self.s.save_appointment(dict(row, status=status), row)
            row = self.s.find("appointments", row["id"])
        self.assertRaises(Invalid, self.s.save_appointment, self.booking, row)
        self.book()

    def test_atomic_booking(self):
        def attempt(_):
            try:
                return self.book()
            except Invalid:
                return "blocked"

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(attempt, range(2)), ["APT-000001", "blocked"])

    def test_slot_length(self):
        self.s.change_duration(60)
        self.book()
        self.s.change_duration(15)
        self.assertRaises(Invalid, self.book, time="09:45")
        self.book(time="10:00")

    def test_history_and_finance(self):
        patient = self.booking["patient_id"]
        self.s.save_medical(
            dict(
                self.booking,
                visit=str(date.today()),
                symptoms="Test",
                medication="Not Prescribed",
                diagnosis="Test",
                treatment="Review",
            )
        )
        self.assertEqual(len(self.s.rows("medical", patient)), 1)
        data = dict(
            patient_id=patient,
            service="Consultation",
            total="25.40",
            paid="1.99",
            method="Cash",
            paid_on=str(date.today()),
            billed=str(date.today()),
        )
        self.s.save_bill(data)
        self.assertRaises(Invalid, self.s.save_bill, dict(data, paid="500"))
        self.assertEqual(self.s.rows("bills", patient)[0]["balance"], "23.41")
        self.other()
        self.assertRaises(Invalid, self.s.delete, "patients", self.s.rows("patients"))
        self.assertEqual(len(self.s.rows("patients")), 2)

    def test_csv(self):
        from reporting import ReportService

        path = self.dir / "report.csv"
        ReportService(PatientService(self.db, self.s.auth)).export(path)
        self.assertIn("Date of birth", path.read_text(encoding="utf-8-sig"))


class UpgradeAndRecoveryTests(Base):
    def test_fixed_line_normalization(self):
        self.assertEqual(phone("011 234 5678"), "+251112345678")

    def test_unsupported_schema_is_unchanged(self):
        source = self.dir / "unknown.db"
        con = sqlite3.connect(source)
        con.execute("CREATE TABLE unrelated (value TEXT)")
        con.commit()
        con.close()
        before = source.read_bytes()
        with self.assertRaises(Invalid):
            Database(source)
        self.assertEqual(before, source.read_bytes())

    def test_atomic_account_reset_and_revocation(self):
        r = self.receptionist()
        with self.assertRaises(Invalid):
            self.s.auth.edit_account(r.actor, "New Name", "admin", "new passphrase", "new passphrase")
        self.assertEqual(r.auth.current_user().full_name, "Staff Member")
        self.s.auth.reset_password(r.actor, "new passphrase", "new passphrase")
        self.assertRaises(SessionExpired, r.rows, "patients")
        self.assertEqual(auth.authenticate(self.db, "staff", "new passphrase").actor, r.actor)

    def test_manual_id_rejected_after_delete(self):
        self.s.save_patient(PERSON, explicit="KRG-000080")
        self.s.delete("patients", self.s.rows("patients"))
        self.assertRaisesRegex(
            Invalid, "this ID already exists", self.s.save_patient, {}, explicit="krg-000080"
        )
        self.assertEqual(self.register(), "KRG-000081")
