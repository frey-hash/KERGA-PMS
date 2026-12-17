"""Visits, bills and payments. Amounts in SQLite are integer hundredths of one birr."""

from datetime import date

import validation as v
from config import METHODS
from database import Authorized, check_version, get, log, now, store


def check_links(db, data, clinical=False):
    """Look up IDs again at save time. A selector may have been open for a while."""
    patient = get(db, "patients", data.get("patient_id"))
    links = dict(patient_id=patient["id"], appointment_id=data.get("appointment_id") or None)
    if clinical:
        links["doctor_id"] = get(db, "doctors", data.get("doctor_id"))["id"]
    if links["appointment_id"]:
        booking = get(db, "appointments", links["appointment_id"])
        if booking["patient_id"] != patient["id"] or clinical and booking["doctor_id"] != links["doctor_id"]:
            raise v.Invalid("Select an appointment for the same patient and doctor.")
    return links


def past_date(value, label):
    day = v.iso(value, label)
    if day > date.today():
        raise v.Invalid(f"{label} cannot be in the future.")
    return day.isoformat()


def post_payment(db, bill, amount, data, actor):
    """Append an event and update the cached balance in the same transaction."""
    method = v.choice(data.get("method"), METHODS, "payment method")
    day = past_date(data.get("paid_on"), "Payment date")
    if day < bill["billed"]:
        raise v.Invalid("The payment cannot precede the bill.")
    if bill["cancelled"] or amount <= 0 or bill["paid"] + amount > bill["total"]:
        raise v.Invalid("Choose an open bill and a positive payment within its balance.")
    db.execute(
        """INSERT INTO payments(bill_id,amount,method,paid_on,recorded_by,recorded_at)
                  VALUES (?,?,?,?,?,?)""",
        (bill["id"], amount, method, day, actor, now()),
    )
    db.execute(
        "UPDATE bills SET paid=paid+?,updated=?,revision=revision+1 WHERE id=?", (amount, now(), bill["id"])
    )
    log(db, actor, "Payment recorded", bill["id"])


class Encounters(Authorized):
    def save_medical(self, data, original=None, *, confirmed=None):
        with self.access("medical", True) as db:
            old = check_version(db, "medical", original)
            values = check_links(db, data, True)
            values.update(visit=past_date(data.get("visit"), "Visit date"))
            for key in ("symptoms", "diagnosis", "treatment", "medication", "notes"):
                values[key] = v.narrative(data.get(key), key.capitalize(), key != "notes")
            same_day = db.execute(
                """SELECT * FROM medical WHERE patient_id=? AND visit=? AND id<>?
                                ORDER BY id""",
                (values["patient_id"], values["visit"], old["id"] if old else ""),
            ).fetchall()
            ticket = (tuple(values.items()), tuple((row["id"], row["revision"]) for row in same_day))
            for row in same_day:
                if all(v.key(row[key]) == v.key(value) for key, value in values.items()):
                    raise v.Invalid("This visit is already recorded.")
            if same_day and ticket != confirmed:
                raise v.ActionReview(
                    f"{len(same_day)} other visit(s) on this date. Confirm this is a separate encounter.",
                    ticket,
                )
            values.update(updated=now())
            if not old:
                values.update(created=now(), created_by=self.actor)
            code = store(db, "medical", values, old)
            log(
                db,
                self.actor,
                "Medical visit updated" if old else "Medical visit recorded",
                code,
                "Same-day visit reviewed" if same_day else "",
            )
        return code

    def save_bill(self, data, original=None):
        with self.access("bills", True) as db:
            old = check_version(db, "bills", original)
            values = check_links(db, data)
            values.update(
                billed=past_date(data.get("billed"), "Billing date"),
                service=v.field(data.get("service"), "Service"),
                total=v.cents(data.get("total")),
            )
            paid = v.cents(data.get("paid", "0"))
            if not values["total"] or paid > values["total"]:
                raise v.Invalid("Enter a positive total and a payment no greater than the bill.")
            if old and (old["paid"] or old["cancelled"] or paid):
                raise v.Invalid("Only unpaid bills can be edited. Use Record Payment to add a payment.")
            if db.execute(
                """SELECT id FROM bills WHERE patient_id=? AND service=? AND billed=? AND total=?
                            AND appointment_id IS ? AND id<>? AND cancelled=0""",
                (
                    values["patient_id"],
                    values["service"],
                    values["billed"],
                    values["total"],
                    values["appointment_id"],
                    old["id"] if old else "",
                ),
            ).fetchone():
                raise v.Invalid("This bill already exists. Check the service or appointment.")
            values.update(updated=now())
            if not old:
                values.update(created=now(), created_by=self.actor, paid=0)
            code = store(db, "bills", values, old)
            log(db, self.actor, "Bill updated" if old else "Bill created", code)
            if paid:
                post_payment(db, get(db, "bills", code), paid, data, self.actor)
        return code

    def pay(self, original, amount, method, paid_on):
        with self.access("bills", True) as db:
            bill = check_version(db, "bills", original)
            post_payment(db, bill, v.cents(amount), dict(method=method, paid_on=paid_on), self.actor)

    def cancel_bill(self, original):
        with self.access("bills", True, admin_only=True) as db:
            bill = check_version(db, "bills", original)
            if bill["paid"] or bill["cancelled"]:
                raise v.Invalid("Only unpaid, open bills can be cancelled.")
            store(db, "bills", dict(cancelled=1, updated=now()), bill)
            log(db, self.actor, "Bill cancelled", bill["id"])

    def history(self, code):
        with self.access("bills") as db:
            get(db, "bills", code)
            return [
                dict(row, amount=v.money(row["amount"]))
                for row in db.execute("SELECT * FROM payments WHERE bill_id=? ORDER BY id", (code,))
            ]
