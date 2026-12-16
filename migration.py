"""Upgrade the supplied v0 or v1 schema in one transaction after a verified snapshot."""

import sqlite3
from contextlib import closing
from datetime import datetime

from config import PREFIX, ROOT
from database import log, store
from validation import Invalid, key, phone


def initialize(database, db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    tables = {
        r[0]
        for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    }
    if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
        raise Invalid("Integrity check failed. Restore a verified backup.")
    base = {
        "users",
        "patients",
        "doctors",
        "appointments",
        "medical",
        "bills",
        "issued",
        "counters",
        "logs",
        "settings",
    }
    if version == 2 and tables == base | {"payments"}:
        # Check the columns required by the release before showing the first form.
        db.execute("SELECT auth_version,failures,retry_after FROM users LIMIT 0")
        db.execute("SELECT paid_on,amount,method,opening FROM payments LIMIT 0")
        db.execute("SELECT symptoms,medication,appointment_id FROM medical LIMIT 0")
        db.execute("SELECT registered,registered_by,status FROM doctors LIMIT 0")
        db.execute("SELECT cancelled,appointment_id FROM bills LIMIT 0")
        db.execute("SELECT result,module FROM logs LIMIT 0")
        return
    known_legacy = version == 0 and (not tables or tables == {"users", "patients"})
    known_previous = version == 1 and tables == base
    if not (known_legacy or known_previous):
        raise Invalid("Unrecognized database. No changes were made. Review the schema before upgrading.")
    if tables:
        accounts = credentials(db)
        count_before = db.execute("SELECT count(*) FROM patients").fetchone()[0]
        snapshot(database.path, "before")
    if version == 0:
        install_base(db, tables)
    else:
        # Rebuild reservations for installations with an incomplete sequence.
        import re

        for table, prefix in PREFIX.items():
            largest = 0
            db.execute(f"INSERT OR IGNORE INTO issued SELECT ?,id FROM {table}", (table,))
            for row in db.execute("SELECT id FROM issued WHERE kind=?", (table,)):
                match = re.fullmatch(prefix + "-([0-9]{1,17})", row[0], re.I)
                if match:
                    largest = max(largest, int(match[1]))
            db.execute(
                "INSERT INTO counters VALUES(?,?) ON CONFLICT(kind) DO UPDATE SET last=max(last,excluded.last)",
                (table, largest),
            )
    run_sql(db, "schema_v2.sql")
    if tables:
        if (
            credentials(db) != accounts
            or db.execute("SELECT count(*) FROM patients").fetchone()[0] != count_before
        ):
            raise Invalid("Account or patient verification failed. Upgrade cancelled.")
        log(db, 0, "Database upgraded", str(count_before), f"Version {version} to 2")
    verify(db)


def credentials(db):
    return [
        tuple(row)
        for row in db.execute(
            "SELECT user_id,username,password_hash,password_salt,password_iterations,role,account_status FROM users ORDER BY user_id"
        )
    ]


def verify(db):
    if (
        db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
        or db.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise Invalid("Database integrity or record links failed verification.")
    if db.execute("""SELECT id FROM bills WHERE paid<>(SELECT coalesce(sum(amount),0)
                     FROM payments WHERE bill_id=bills.id) LIMIT 1""").fetchone():
        raise Invalid("Bill totals and payment history disagree.")


def snapshot(source, purpose):
    """Read from a second connection while the caller excludes other writers."""
    path = source.with_name(source.name + datetime.now().strftime(f".{purpose}-%Y%m%d-%H%M%S-%f.bak"))
    path.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(path)) as dest:
        src.backup(dest)
        if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise Invalid("Snapshot verification failed. Operation cancelled.")
    return path


def run_sql(db, filename):
    # Execute each statement inside the existing transaction (executescript would commit).
    for statement in (ROOT / filename).read_text(encoding="utf-8").split(";"):
        if statement.strip():
            db.execute(statement)


def install_base(db, tables):
    if tables:
        required = {
            "patient_id",
            "full_name",
            "age",
            "gender",
            "phone",
            "address",
            "blood_group",
            "status",
            "registered_date",
            "registered_by",
        }
        if {r[1] for r in db.execute("PRAGMA table_info(patients)")} != required:
            raise Invalid("Unexpected patient columns. Review the schema before upgrading.")
        db.execute("ALTER TABLE patients RENAME TO original_patients")
        db.execute("DROP INDEX IF EXISTS patients_registration_date")
    run_sql(db, "schema.sql")
    for field in ("auth_version", "failures", "retry_after"):
        db.execute(f"ALTER TABLE users ADD COLUMN {field} INTEGER NOT NULL DEFAULT 0")
    if tables:
        count = 0
        for r in db.execute("SELECT * FROM original_patients ORDER BY rowid"):
            try:
                number, flag = phone(r["phone"]), 0
            except Invalid:
                number, flag = r["phone"], 1
            values = dict(
                name=r["full_name"],
                name_key=key(r["full_name"]),
                dob=None,
                legacy_age=str(r["age"]),
                phone=number,
                phone_review=flag,
                gender=r["gender"],
                address=r["address"],
                blood=r["blood_group"],
                status=r["status"],
                registered=r["registered_date"],
                registered_by=r["registered_by"],
            )
            store(db, "patients", values, explicit=r["patient_id"])
            count += 1
        if count != db.execute("SELECT count(*) FROM patients").fetchone()[0]:
            raise Invalid("Patient counts do not match. Upgrade cancelled.")
        db.execute("DROP TABLE original_patients")
