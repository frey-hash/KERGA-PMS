"""Upgrade the supplied v0 schema in one transaction after a verified snapshot."""

import sqlite3
from contextlib import closing
from datetime import datetime

from config import ROOT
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
    if version == 1 and {"users", "patients", "issued", "logs", "appointments"} <= tables:
        return
    if version or tables and tables != {"users", "patients"}:
        raise Invalid("Unrecognized database. No changes were made. Review the schema before upgrading.")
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
        # Another connection can take a consistent snapshot while BEGIN IMMEDIATE excludes writers.
        path = database.path.with_name(
            database.path.name + datetime.now().strftime(".before-%Y%m%d-%H%M%S-%f.bak")
        )
        path.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(database.path)) as src, closing(sqlite3.connect(path)) as dest:
            src.backup(dest)
            if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise Invalid("Snapshot verification failed. Upgrade cancelled.")
        db.execute("ALTER TABLE patients RENAME TO original_patients")
        db.execute("DROP INDEX IF EXISTS patients_registration_date")
    for statement in (ROOT / "schema.sql").read_text(encoding="utf-8").split(";"):
        if statement.strip():
            db.execute(statement)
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
        log(db, 0, "Database upgraded", str(count))
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise Invalid("Broken record links. Upgrade cancelled.")
