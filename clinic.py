"""Shared service layer used by GUI and tests. No widget has to execute SQL."""

import sqlite3
from datetime import date

import validation as v
from appointments import Calendar
from config import PREFIX
from database import check_version, get, log, now, store
from patients import Patients

READS = {
    "patients": """SELECT p.*,coalesce(s.full_name,'Unknown') registrar
                   FROM patients p LEFT JOIN users s ON s.user_id=p.registered_by ORDER BY p.rowid DESC""",
    "doctors": "SELECT * FROM doctors ORDER BY name",
    "appointments": """SELECT a.*,p.name patient,d.name doctor FROM appointments a
        JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id""",
    "medical": """SELECT a.*,p.name patient,d.name doctor FROM medical a
        JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id""",
    "bills": "SELECT a.*,p.name patient FROM bills a JOIN patients p ON p.id=a.patient_id",
    "staff": """SELECT user_id id,full_name name,username,role,account_status status,
                created_at created FROM users ORDER BY full_name""",
    "logs": "SELECT * FROM logs ORDER BY id DESC",
}
ORDER = {"appointments": "starts", "medical": "visit DESC", "bills": "billed DESC"}


def display_data(table, row):
    r = dict(row)
    if table == "patients":
        r["age"] = v.age(r["dob"])
        flags = []
        if not r["dob"]:
            flags.append("Missing DOB")
        if r["phone_review"]:
            flags.append("Review phone")
        r["review"] = ", ".join(flags) or "Complete"
    if table == "appointments":
        r.update(date=r["starts"][:10], time=r["starts"][11:16])
    if table == "bills":
        r.update(
            status="Paid" if r["paid"] == r["total"] else "Partial" if r["paid"] else "Unpaid",
            balance=v.money(r["total"] - r["paid"]),
            total=v.money(r["total"]),
            paid=v.money(r["paid"]),
        )
    return r


def matches(row, query):
    query = v.key(query)
    if not query:
        return True
    try:
        query = v.phone(query)
    except v.Invalid:
        pass
    compact = "".join(c for c in query if c.isdigit() or c == "+")
    if "phone" in row and compact and not any(c.isalpha() for c in query):
        local = row["phone"].replace("+251", "0", 1)
        if compact in local or compact in row["phone"]:
            return True
    return any(
        query in v.key(value)
        for k, value in row.items()
        if k not in ("revision", "phone_review", "legacy_age")
    )


class Clinic(Patients, Calendar):
    def logout(self):
        with self.database.transaction(True) as db:
            log(db, self.actor, "Signed out")
        self.auth.logout()

    def rows(self, table, patient_id=None):
        sql = READS[table]
        params = ()
        if patient_id is not None:
            if table not in ORDER:
                raise v.Invalid("This record type cannot be filtered by patient.")
            sql += " WHERE a.patient_id=?"
            params = (patient_id,)
        if table in ORDER:
            sql += " ORDER BY a." + ORDER[table]
        with self.access(table) as db:
            return [display_data(table, row) for row in db.execute(sql, params)]

    def find(self, table, code):
        sql = READS[table].split(" ORDER BY ")[0]
        with self.access(table) as db:
            row = db.execute(f"SELECT * FROM ({sql}) WHERE id=? COLLATE NOCASE", (code,)).fetchone()
            if row:
                return display_data(table, row)
        raise v.Invalid("Record no longer available. Refresh the list.")

    def delete(self, table, records):
        if table not in PREFIX or table == "staff" or not records:
            raise v.Invalid("Select records first.")
        with self.access(table, True, admin_only=True) as db:
            for item in records:
                old = check_version(db, table, item)
                db.execute(f"DELETE FROM {table} WHERE id=?", (old["id"],))
                log(db, self.actor, "Deleted · " + table, old["id"])

    def _save_link(self, table, values, original):
        if table not in ("medical", "bills"):
            raise v.Invalid("Invalid linked record type.")
        with self.access(table, True) as db:
            old = check_version(db, table, original)
            get(db, "patients", values["patient_id"])
            if table == "medical":
                get(db, "doctors", values["doctor_id"])
            where = " AND ".join(k + "=?" for k in values)
            if db.execute(
                f"SELECT id FROM {table} WHERE {where} AND id<>?",
                (*values.values(), old["id"] if old else ""),
            ).fetchone():
                raise v.Invalid("This entry already exists.")
            values.update(updated=now())
            if not old:
                values.update(created=now(), created_by=self.actor)
            code = store(db, table, values, old)
            log(db, self.actor, ("Updated · " if old else "Created · ") + table, code)
        return code

    def save_medical(self, data, original=None):
        visit = v.iso(data.get("visit"), "Visit date")
        if visit > date.today():
            raise v.Invalid("A visit cannot be in the future.")
        return self._save_link(
            "medical",
            dict(
                patient_id=data.get("patient_id"),
                doctor_id=data.get("doctor_id"),
                visit=visit.isoformat(),
                diagnosis=v.field(data.get("diagnosis"), "Diagnosis", 500),
                treatment=v.field(data.get("treatment"), "Treatment", 1000),
                notes=v.field(data.get("notes"), "Notes", 2000, False),
            ),
            original,
        )

    def save_bill(self, data, original=None):
        amount = v.cents(data.get("total"))
        paid = v.cents(data.get("paid"))
        if not amount or paid > amount:
            raise v.Invalid("Enter a positive total and a payment no greater than the bill.")
        billed = v.iso(data.get("billed"), "Billing date")
        if billed > date.today():
            raise v.Invalid("Billing date cannot be in the future.")
        return self._save_link(
            "bills",
            dict(
                patient_id=data.get("patient_id"),
                service=v.field(data.get("service"), "Service"),
                billed=billed.isoformat(),
                total=amount,
                paid=paid,
            ),
            original,
        )

    def backup(self, destination):
        """Use SQLite's snapshot API. Never overwrite an existing backup."""
        from pathlib import Path

        with self.access("settings", admin_only=True) as db:
            with Path(destination).open("xb"):
                pass
            target = sqlite3.connect(destination)
            try:
                db.backup(target)
                if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise v.Invalid("Backup integrity check failed.")
            finally:
                target.close()
        with self.access("settings", True) as db:
            log(db, self.actor, "Database backed up")
