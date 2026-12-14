"""Shared service layer used by GUI and tests. No widget has to execute SQL."""

import validation as v
from analytics import Analytics
from appointments import Calendar
from config import PREFIX
from database import check_version, log
from encounters import Encounters
from patients import Patients
from recovery import Recovery

READS = {
    "patients": """SELECT p.*,coalesce(s.full_name,'Unknown') registrar
                   FROM patients p LEFT JOIN users s ON s.user_id=p.registered_by ORDER BY p.rowid DESC""",
    "doctors": "SELECT d.*,coalesce(u.full_name,'Unknown') registrar FROM doctors d LEFT JOIN users u ON d.registered_by=u.user_id ORDER BY name",
    "appointments": """SELECT a.*,p.name patient,d.name doctor,d.specialty,d.availability,u.full_name creator FROM appointments a LEFT JOIN users u ON u.user_id=a.created_by
        JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id""",
    "medical": """SELECT a.*,p.name patient,d.name doctor,u.full_name creator FROM medical a LEFT JOIN users u ON u.user_id=a.created_by
        JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id""",
    "bills": "SELECT a.*,p.name patient,u.full_name creator FROM bills a LEFT JOIN users u ON u.user_id=a.created_by JOIN patients p ON p.id=a.patient_id",
    "staff": """SELECT user_id id,full_name name,username,role,account_status status,
                created_at created FROM users ORDER BY full_name""",
    "logs": "SELECT l.*,coalesce(u.username,'System / unknown') username FROM logs l LEFT JOIN users u ON l.actor=u.user_id ORDER BY id DESC",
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
        if r["cancelled"]:
            r["status"] = "Cancelled"
        elif r["paid"] == r["total"]:
            r["status"] = "Paid"
        elif r["paid"] > 0:
            r["status"] = "Partially Paid"
        else:
            r["status"] = "Unpaid"
        r.update(
            balance="0.00" if r["cancelled"] else v.money(r["total"] - r["paid"]),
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


class Clinic(Patients, Calendar, Encounters, Recovery, Analytics):
    """One signed-in service. Each parent groups a related set of operations."""

    def logout(self, action="Signed out"):
        with self.database.transaction(True) as db:
            log(db, self.actor, action)
        self.auth.logout()

    def rows(self, table, patient_id=None):
        """Read a permitted list, optionally for just one patient, as dictionaries."""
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
        """A failed link or version check rolls back the entire selection."""
        if table not in PREFIX or table == "staff" or not records:
            raise v.Invalid("Select records first.")
        with self.access(table, True, admin_only=True) as db:
            for item in records:
                old = check_version(db, table, item)
                if table == "bills" and old["paid"]:
                    raise v.Invalid("Bills with payments must be retained.")
                db.execute(f"DELETE FROM {table} WHERE id=?", (old["id"],))
                log(db, self.actor, "Deleted · " + table, old["id"])
