"""A booking occupies a half-open local-time interval [start, end)."""

from datetime import datetime, timedelta

import validation as v
from config import ACTIVE, APPOINTMENT_STATUS, AVAILABILITY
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
    def save_doctor(self, data, original=None):
        with self.access("doctors", True) as db:
            old = check_version(db, "doctors", original)
            values = dict(
                name=v.person(data.get("name")),
                phone=v.phone(data.get("phone")),
                specialty=v.field(data.get("specialty"), "Specialization"),
                availability=v.choice(data.get("availability"), AVAILABILITY, "availability"),
            )
            rows = db.execute(
                "SELECT * FROM doctors WHERE phone=? AND id<>?", (values["phone"], old["id"] if old else "")
            )
            if any(v.key(r["name"]) == v.key(values["name"]) for r in rows):
                raise v.Invalid("A doctor with this name and number already exists.")
            code = store(db, "doctors", values, old)
            log(db, self.actor, "Doctor updated" if old else "Doctor added", code)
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
                if doctor["availability"] != "Available":
                    raise v.Invalid("Choose an available doctor.")
            if status in ACTIVE:
                check_conflicts(db, values, old["id"] if old else "")
            if not old:
                values.update(created=now(), created_by=self.actor)
            code = store(db, "appointments", values, old)
            log(db, self.actor, "Appointment · " + status, code)
        return code
