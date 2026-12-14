"""Search, filter, select and act on records in the current module."""

from datetime import date

import customtkinter as c

import filters
from clinic import matches
from config import ACTIVE, APPOINTMENT_STATUS, AVAILABILITY, GENDERS, PATIENT_STATUS, ROLE_LABELS
from database import now
from registration import ACTIONS, edit_dialog
from ui import CARD, LINE, MUTED, Grid, button, combo, confirm, entry, frame, label
from validation import Invalid

COLUMNS = {
    "patients": [
        ("id", "Patient ID", 120),
        ("name", "Full name", 180),
        ("age", "Age", 64),
        ("gender", "Gender", 89),
        ("phone", "Phone", 145),
        ("status", "Status", 95),
        ("registered", "Registered", 116),
        ("review", "Demographics", 150),
        ("dob", "Birth date", 116),
        ("blood", "Blood", 74),
        ("address", "Address", 180),
        ("registrar", "Registered by", 150),
    ],
    "doctors": [
        ("id", "Doctor ID", 125),
        ("name", "Full name", 175),
        ("specialty", "Specialization", 155),
        ("availability", "Availability", 135),
        ("status", "Status", 105),
        ("registered", "Registered", 115),
        ("registrar", "Registered by", 162),
        ("phone", "Phone", 145),
    ],
    "appointments": [
        ("id", "Booking ID", 118),
        ("date", "Date", 110),
        ("time", "Time", 72),
        ("patient", "Patient", 160),
        ("doctor", "Doctor", 160),
        ("status", "Status", 112),
        ("minutes", "Minutes", 86),
        ("reason", "Reason", 185),
        ("specialty", "Specialization", 153),
        ("availability", "Availability", 135),
        ("creator", "Booked by", 150),
    ],
    "medical": [
        ("id", "Record ID", 118),
        ("visit", "Visit date", 115),
        ("patient", "Patient", 170),
        ("doctor", "Doctor", 165),
        ("diagnosis", "Diagnosis", 195),
        ("treatment", "Treatment", 200),
        ("symptoms", "Symptoms", 184),
        ("medication", "Medication", 165),
        ("appointment_id", "Appointment", 135),
        ("creator", "Recorded by", 145),
        ("notes", "Notes", 210),
    ],
    "bills": [
        ("id", "Bill ID", 115),
        ("billed", "Billed", 112),
        ("patient", "Patient", 165),
        ("service", "Service", 150),
        ("total", "Total (ETB)", 112),
        ("paid", "Paid", 95),
        ("balance", "Balance", 105),
        ("status", "Status", 144),
        ("appointment_id", "Appointment", 135),
        ("creator", "Created by", 145),
    ],
    "staff": [
        ("id", "ID", 65),
        ("name", "Full name", 175),
        ("username", "Username", 135),
        ("role", "Role", 140),
        ("status", "Status", 100),
        ("created", "Created", 120),
    ],
    "logs": [
        ("stamp", "Date and time", 175),
        ("username", "Username", 140),
        ("module", "Module", 120),
        ("result", "Result", 98),
        ("actor", "Staff ID", 88),
        ("id", "Log ID", 80),
        ("action", "Activity", 275),
        ("target", "Record", 115),
        ("detail", "Details", 320),
    ],
}
FILTERS = dict(
    patients=PATIENT_STATUS + ("Needs review", "Today"),
    doctors=AVAILABILITY + PATIENT_STATUS,
    appointments=APPOINTMENT_STATUS + ("Today", "Upcoming"),
    bills=("Unpaid", "Partially Paid", "Paid", "Cancelled"),
    staff=PATIENT_STATUS,
)


class Records(c.CTkFrame):
    def __init__(self, parent, app, table):
        super().__init__(parent, fg_color=CARD, border_color=LINE, border_width=1, corner_radius=15)
        self.app, self.table, self.session = app, table, app.clinic
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        toolbar = frame(self)
        toolbar.grid(row=0, column=0, padx=18, pady=18, sticky="ew")
        toolbar.grid_columnconfigure(0, weight=1)
        prompt = "Search…"
        self.search = entry(toolbar, prompt, width=140)
        self.search.grid(row=0, column=0, sticky="ew")
        self.search.bind("<KeyRelease>", self.filter)
        self.search.bind("<Return>", self.filter)
        self.extra = {}
        self.filters = []
        if table in filters.FIELDS:
            self.advanced = button(
                toolbar,
                "Filters",
                lambda: filters.open_filters(self),
                "list-filter",
                "soft",
                width=98,
                height=40,
            )
            self.advanced.grid(row=0, column=1, padx=(8, 0))
        if table == "patients":
            self.gender = combo(toolbar, ("All genders",) + GENDERS, command=self.filter, width=142)
            self.gender.grid(row=0, column=1, padx=(8, 0))
            self.filters.append(self.gender)
        if table in FILTERS:
            self.status = combo(toolbar, ("All statuses",) + FILTERS[table], command=self.filter, width=158)
            self.status.grid(row=0, column=2, padx=(8, 0))
            self.filters.append(self.status)
        button(toolbar, "", self.show_all, "refresh-cw", "outline", height=40, width=40).grid(
            row=0, column=3, padx=(8, 0)
        )
        if self.session.allowed(table, True) and table != "logs":
            button(
                toolbar, ACTIONS.get(table, "New Receptionist"), self.add, "plus", height=40, width=171
            ).grid(row=0, column=4, padx=(8, 0))
        self.gridview = Grid(self, COLUMNS[table], self.view)
        self.gridview.grid(row=1, column=0, padx=12, sticky="nsew")
        self.tree = self.gridview.tree
        self.tree.bind("<<TreeviewSelect>>", self.count)
        self.tree.bind("<Control-a>", self.select_all)
        bar = frame(self)
        bar.grid(row=2, column=0, padx=17, pady=(5, 6), sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        self.counter = label(bar, "", 12, fg=MUTED)
        self.counter.grid(row=0, column=0, sticky="w")
        for j, (caption, action) in enumerate(
            [("Select all", self.select_all), ("Clear selection", self.clear_selection)], 1
        ):
            button(bar, caption, action, kind="quiet", size=12, height=30).grid(row=0, column=j, padx=(8, 0))
        row = frame(self)
        row.grid(row=3, column=0, padx=17, pady=(2, 18), sticky="ew")
        row.grid_columnconfigure(6, weight=1)
        button(row, "View Details", self.view, "eye", "soft", width=132).grid(row=0, column=0)
        if self.session.allowed(table, True) and table != "logs":
            button(
                row,
                "Edit / Reschedule" if table == "appointments" else "Edit",
                self.edit,
                "pencil",
                "blue",
                width=164 if table == "appointments" else 94,
            ).grid(row=0, column=1, padx=(8, 0))
        if table == "appointments":
            button(
                row, "Complete", lambda: self.transition("Completed"), "circle-check", "outline", width=117
            ).grid(row=0, column=2, padx=(8, 0))
            button(row, "Cancel", lambda: self.transition("Cancelled"), "x", "outline", width=95).grid(
                row=0, column=3, padx=(8, 0)
            )
        if table == "bills":
            button(row, "Payment", self.payment, kind="outline", width=100).grid(row=0, column=2, padx=(8, 0))
            button(row, "Receipt", self.receipt, kind="outline", width=90).grid(row=0, column=3, padx=(8, 0))
            if self.session.admin:
                button(row, "Cancel bill", self.cancel_bill, kind="outline", width=110).grid(
                    row=0, column=4, padx=(8, 0)
                )
        if self.session.admin and table not in ("logs", "staff"):
            button(row, "Delete", self.delete, "trash-2", "danger", width=106).grid(row=0, column=7)
        self.refresh()

    def payment(self):
        from billing import payment

        return payment(self, self.app, self.gridview.one(), self.refresh)

    def receipt(self):
        from billing import receipt

        return receipt(self, self.app, self.gridview.one()["id"])

    def cancel_bill(self):
        bill = self.gridview.one()
        if confirm(
            self,
            "Cancel bill?",
            f"Cancel {bill['id']}? This retains the unpaid bill in the history.",
            "Cancel bill",
            True,
        ):
            self.session.cancel_bill(bill)
            self.refresh()
            self.app.success("Bill cancelled", bill["id"])

    def show_all(self):
        self.extra = {}
        self.search.delete(0, "end")
        for widget in self.filters:
            widget.set(widget.cget("values")[0])
        self.refresh()

    def refresh(self):
        self.data = self.session.rows(self.table)
        if self.table == "staff":
            for row in self.data:
                row["role"] = ROLE_LABELS[row["role"]]
        self.filter()

    def filter(self, *_):
        if self.table in filters.FIELDS:
            self.advanced.configure(text=f"Filters ({len(self.extra)})" if self.extra else "Filters")

        def include(r):
            if not filters.accepts(self.table, r, self.extra):
                return False
            if self.table == "patients" and self.gender.get() not in ("All genders", r["gender"]):
                return False
            if self.table in FILTERS:
                f = self.status.get()
                if f == "Needs review" and r["review"] == "Complete":
                    return False
                if f == "Today" and r.get("date", r.get("registered")) != str(date.today()):
                    return False
                if f == "Upcoming" and (r["status"] not in ACTIVE or r["starts"] < now()):
                    return False
                if f not in (
                    "All statuses",
                    "Needs review",
                    "Today",
                    "Upcoming",
                    r.get("status"),
                    r.get("availability") if self.table == "doctors" else None,
                ):
                    return False
            return matches(r, self.search.get())

        self.gridview.fill(
            [r for r in self.data if include(r)],
            "No matching records" if self.data or self.search.get() else "No records yet",
        )
        self.count()

    def count(self, *_):
        self.counter.configure(
            text=f"{len(self.gridview.data)} records   ·   {len(self.tree.selection())} selected"
        )

    def select_all(self, *_):
        self.tree.selection_set(self.tree.get_children())
        return "break"

    def clear_selection(self):
        self.tree.selection_remove(self.tree.selection())

    def add(self):
        if self.table == "patients":
            self.app.navigate("register")
        elif self.table == "staff":
            from users import staff_dialog

            return staff_dialog(self, self.app)
        else:
            return edit_dialog(self, self.app, self.table)

    def view(self):
        from patient_page import details, record_view

        row = self.gridview.one()
        if self.table == "patients":
            return details(self, self.app, row["id"])
        return record_view(self, self.app, self.table, row)

    def edit(self):
        row = self.gridview.one()
        if self.table == "staff":
            from users import staff_dialog

            return staff_dialog(self, self.app, row)
        if self.table == "bills" and row["status"] != "Unpaid":
            raise Invalid("Use Payment for a partial bill. Only unpaid bills can be edited.")
        return edit_dialog(self, self.app, self.table, row)

    def transition(self, status):
        row = self.gridview.one()
        if row["status"] not in ("Scheduled", "Confirmed"):
            raise Invalid("Select a scheduled or confirmed appointment.")
        if confirm(
            self,
            "Update appointment",
            f"Mark {row['id']} for {row['patient']} as {status.lower()}?",
            "Confirm",
        ):
            self.session.save_appointment(dict(row, status=status), row)
            self.refresh()
            self.app.notify("Appointment updated")

    def delete(self):
        rows = self.gridview.selected()
        if not rows:
            raise Invalid("Select at least one record to delete.")
        desc = (
            f"{len(rows)} selected records"
            if len(rows) > 1
            else f"1 selected record · {rows[0].get('name', '')} ({rows[0]['id']})"
        )
        if confirm(
            self,
            "Delete records?",
            f"Permanently delete {desc}? Linked records and bills with payments are protected. This action cannot be undone.",
            "Delete",
            True,
        ):
            self.session.delete(self.table, rows)
            self.refresh()
            self.app.notify(f"Deleted {len(rows)} record(s)")
