"""A booking occupies a half-open local-time interval [start, end)."""

from datetime import datetime, timedelta

import validation as v
from config import ACTIVE, APPOINTMENT_STATUS, AVAILABILITY, STATUSES
from database import Authorized, check_version, get, log, now, store

TRANSITIONS = {
    "Scheduled": APPOINTMENT_STATUS,
    "Confirmed": ("Confirmed", "Completed", "Cancelled", "No-show"),
    "Completed": ("Completed",),
    "Cancelled": ("Cancelled",),
    "No-show": ("No-show",),
}


def check_conflicts(db, values, current_id):
    start = datetime.fromisoformat(values["starts"])
    end = start + timedelta(minutes=values["minutes"])
    rows = db.execute(
        """
        SELECT id,doctor_id,patient_id FROM appointments
        WHERE id<>? AND status IN ('Scheduled','Confirmed')
        AND (patient_id=? OR doctor_id=?) AND starts<?
        AND datetime(starts, '+' || minutes || ' minutes') > ?
    """,
        (current_id, values["patient_id"], values["doctor_id"], end.isoformat(" "), start.isoformat(" ")),
    )
    for row in rows:
        who = "doctor" if row["doctor_id"] == values["doctor_id"] else "patient"
        raise v.Invalid(f"The {who} already has an overlapping appointment ({row['id']}).")


class Calendar(Authorized):
    def save_doctor(self, data, original=None, *, confirmed=None):
        with self.access("doctors", True) as db:
            old = check_version(db, "doctors", original)
            if data.get("availability") == "Inactive":
                data = dict(data, status="Inactive", availability="Unavailable")
            values = dict(
                status=v.choice(data.get("status", "Active"), STATUSES, "doctor status"),
                name=v.person(data.get("name")),
                phone=v.phone(data.get("phone")),
                specialty=v.field(data.get("specialty"), "Specialization"),
                availability=v.choice(data.get("availability"), AVAILABILITY, "availability"),
            )
            warnings = []
            refs = []
            code = old["id"] if old else ""
            if not old or old["phone"] != values["phone"] or old["name"] != values["name"]:
                for row in db.execute("SELECT * FROM doctors WHERE id<>? ORDER BY id", (code,)):
                    same_name = v.key(row["name"]) == v.key(values["name"])
                    shared = row["phone"] == values["phone"]
                    if same_name and shared and v.key(row["specialty"]) == v.key(values["specialty"]):
                        raise v.Invalid("This doctor's name, phone and specialty already exist.")
                    if same_name or shared:
                        refs.append((row["id"], row["revision"]))
                if refs:
                    warnings.append(
                        f"Similar name or shared phone with {refs[0][0]} ({len(refs)} match). Check that these doctors are distinct."
                    )
            if old and any(old[k] != values[k] for k in ("status", "availability")):
                future = db.execute(
                    """SELECT id,revision FROM appointments WHERE doctor_id=? AND starts>=?
                          AND status IN ('Scheduled','Confirmed') ORDER BY id""",
                    (code, now()),
                ).fetchall()
                if future:
                    refs.extend(tuple(row) for row in future)
                    warnings.append(f"{len(future)} upcoming appointment(s) will remain unchanged.")
            ticket = (code, tuple(values.items()), tuple(refs))
            if warnings and confirmed != ticket:
                raise v.ActionReview(" ".join(warnings), ticket)
            if not old:
                values.update(registered=now()[:10], registered_by=self.actor)
            code = store(db, "doctors", values, old)
            log(
                db,
                self.actor,
                "Doctor updated" if old else "Doctor added",
                code,
                "Review confirmed" if warnings else "",
            )
        return code

    def duration(self):
        with self.access("settings") as db:
            return int(db.execute("SELECT value FROM settings WHERE name='slot_minutes'").fetchone()[0])

    def change_duration(self, value):
        with self.access("settings", True) as db:
            if not str(value).isdigit() or not 5 <= int(value) <= 180:
                raise v.Invalid("Choose a duration between 5 and 180 minutes.")
            db.execute("UPDATE settings SET value=? WHERE name='slot_minutes'", (str(int(value)),))
            log(db, self.actor, "Changed slot duration", str(value))

    def save_appointment(self, data, original=None):
        with self.access("appointments", True) as db:
            old = check_version(db, "appointments", original)
            patient = get(db, "patients", data.get("patient_id"))
            doctor = get(db, "doctors", data.get("doctor_id"))
            start = v.slot(data.get("date"), data.get("time"))
            status = v.choice(
                data.get("status"), TRANSITIONS[old["status"]] if old else ACTIVE, "status transition"
            )
            minutes = (
                old["minutes"]
                if old
                else int(db.execute("SELECT value FROM settings WHERE name='slot_minutes'").fetchone()[0])
            )
            values = dict(
                patient_id=patient["id"],
                doctor_id=doctor["id"],
                starts=start.isoformat(" "),
                minutes=minutes,
                status=status,
                updated=now(),
                reason=v.field(data.get("reason"), "Appointment reason", 500, False),
            )
            changed = not old or any(old[k] != values[k] for k in ("patient_id", "doctor_id", "starts"))
            if changed:
                if status not in ACTIVE:
                    raise v.Invalid("Only active appointments can be rescheduled.")
                if start < datetime.now():
                    raise v.Invalid("Select an appointment time in the future.")
                if old and (old["doctor_id"] != doctor["id"] or old["patient_id"] != patient["id"]):
                    if db.execute(
                        "SELECT id FROM medical WHERE appointment_id=? UNION ALL SELECT id FROM bills WHERE appointment_id=?",
                        (old["id"], old["id"]),
                    ).fetchone():
                        raise v.Invalid("Linked records prevent changing the patient or doctor.")
                if doctor["status"] != "Active" or doctor["availability"] != "Available":
                    raise v.Invalid("Choose an available doctor.")
            if status in ACTIVE:
                check_conflicts(db, values, old["id"] if old else "")
            if not old:
                values.update(created=now(), created_by=self.actor)
            code = store(db, "appointments", values, old)
            log(
                db, self.actor, ("Appointment updated · " if old else "Appointment created · ") + status, code
            )
        return code
