"""Grouped clinic reports. Only developer-defined SQL fragments enter query text."""

from database import Authorized, now
from validation import Invalid, money, validate_date_range

# Each entry describes a source, a date column, a grouping and a fixed condition.
PUBLIC = {
    "Weekly registrations": ("patients", "registered", "date(registered,'-6 days','weekday 1')", "1"),
    "Monthly registrations": ("patients", "registered", "substr(registered,1,7)", "1"),
    "Missing birth dates": ("patients", "registered", "id || '  ' || name", "dob IS NULL"),
    "Doctor specialties": ("doctors", "registered", "specialty", "1"),
    "Doctor availability": (
        "doctors",
        "registered",
        "CASE WHEN status='Inactive' THEN status ELSE availability END",
        "1",
    ),
    "Bookings by doctor": (
        "appointments a JOIN doctors d ON a.doctor_id=d.id",
        "date(starts)",
        "d.name || ' · ' || d.id",
        "1",
    ),
    "Daily appointments": ("appointments", "date(starts)", "date(starts)", "1"),
    "Appointment status": ("appointments", "date(starts)", "status", "1"),
    "Upcoming appointments": (
        "appointments",
        "date(starts)",
        "date(starts)",
        "starts>=:now AND status IN ('Confirmed','Scheduled')",
    ),
    "Completed appointments": ("appointments", "date(starts)", "date(starts)", "status='Completed'"),
    "Cancelled appointments": ("appointments", "date(starts)", "date(starts)", "status='Cancelled'"),
}
CLINICAL = {
    "Daily visits": ("medical", "visit", "visit", "1"),
    "Visits by doctor": (
        "medical m JOIN doctors d ON m.doctor_id=d.id",
        "visit",
        "d.name || ' · ' || d.id",
        "1",
    ),
    "Visits by patient": (
        "medical m JOIN patients p ON m.patient_id=p.id",
        "visit",
        "p.id || '  ' || p.name",
        "1",
    ),
}
BILL_STATUS = """CASE WHEN cancelled THEN 'Cancelled' WHEN paid=0 THEN 'Unpaid'
               WHEN paid=total THEN 'Paid' ELSE 'Partially Paid' END"""
FINANCE = {
    "Payment status": ("bills", "billed", BILL_STATUS, "1"),
    "Charges by bill date": ("bills", "billed", "billed", "cancelled=0"),
    "Outstanding by bill date": ("bills", "billed", "billed", "cancelled=0 AND paid<total"),
    "Receipts by payment date": ("payments", "paid_on", "coalesce(paid_on,'Unknown date')", "1"),
    "Receipts by service": ("payments p JOIN bills b ON b.id=p.bill_id", "paid_on", "service", "1"),
}
SUMS = {
    "Charges by bill date": "sum(total)",
    "Outstanding by bill date": "sum(total-paid)",
    "Receipts by payment date": "sum(amount)",
    "Receipts by service": "sum(amount)",
}


class Analytics(Authorized):
    def report_names(self):
        names = list(PUBLIC)
        if self.admin:
            names.extend(CLINICAL)
            names.extend(FINANCE)
        return names

    def grouped(self, title, start="", end=""):
        """Return group rows and their total. Undated legacy entries appear only for all dates."""
        start, end = validate_date_range(start, end)
        if title not in self.report_names():
            raise Invalid("This report is unavailable for your role.")
        options = {**PUBLIC, **CLINICAL, **FINANCE}
        source, day, group, condition = options[title]
        measure = SUMS.get(title, "count(*)")
        sql = f"""SELECT {group} AS category,{measure} AS amount FROM {source}
                WHERE ({condition}) AND (:start IS NULL OR {day}>=:start)
                AND (:end IS NULL OR {day}<=:end)
                GROUP BY 1 ORDER BY 1"""
        with self.access("reports", admin_only=title not in PUBLIC) as db:
            records = db.execute(sql, dict(start=start, end=end, now=now())).fetchall()
        rows = []
        total = 0
        for row in records:
            total += row["amount"]
            amount = money(row["amount"]) if title in SUMS else row["amount"]
            rows.append(dict(category=row["category"], amount=amount))
        return rows, money(total) if title in SUMS else total

    def overview(self):
        """Keep financial and clinical queries out of the receptionist dashboard."""
        with self.access("dashboard") as db:
            stats = dict(
                db.execute(
                    """SELECT
                (SELECT count(*) FROM doctors) doctors,
                (SELECT count(*) FROM doctors WHERE status='Active' AND availability='Available') available,
                count(*) bookings,
                count(CASE WHEN date(starts)=date(:now) THEN 1 END) due,
                count(CASE WHEN starts>=:now AND status IN ('Scheduled','Confirmed') THEN 1 END) upcoming,
                count(CASE WHEN status='Completed' THEN 1 END) completed
                FROM appointments""",
                    dict(now=now()),
                ).fetchone()
            )
            bookings = [
                dict(r)
                for r in db.execute(
                    """SELECT a.id,a.starts,p.name patient,d.name doctor
                  FROM appointments a JOIN patients p ON p.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id
                  WHERE starts>=? AND a.status IN ('Scheduled','Confirmed') ORDER BY starts LIMIT 10""",
                    (now(),),
                )
            ]
            if self.admin:
                stats["visits"] = db.execute("SELECT count(*) FROM medical").fetchone()[0]
                totals = db.execute("""SELECT coalesce(sum(total),0),coalesce(sum(paid),0),
                       count(CASE WHEN paid<total THEN 1 END) FROM bills WHERE cancelled=0""").fetchone()
                stats.update(
                    charged=money(totals[0]),
                    received=money(totals[1]),
                    owing=money(totals[0] - totals[1]),
                    open_bills=totals[2],
                )
        return stats, bookings
