"""Shared grid form for registration, updates and linked records."""

from datetime import date

import customtkinter as c

from appointments import TRANSITIONS
from config import ACTIVE, AVAILABILITY, BLOOD, GENDERS, PATIENT_STATUS
from patients import DuplicateReview
from ui import (
    ACCENT,
    CARD,
    INK,
    LINE,
    MUTED,
    RED,
    SOFT,
    Grid,
    Modal,
    button,
    calendar_picker,
    combo,
    entry,
    font,
    frame,
    label,
)
from validation import Invalid, age

ACTIONS = {
    "patients": "Register Patient",
    "appointments": "Schedule Appointment",
    "medical": "Add Medical Record",
    "doctors": "Add Doctor",
    "bills": "Create Bill",
}

FIELDS = {
    "patients": [
        ("name", "Full name"),
        ("gender", "Gender"),
        ("dob", "Date of birth"),
        ("age", "Age"),
        ("phone", "Phone number"),
        ("address", "Address"),
        ("blood", "Blood group"),
        ("status", "Patient status"),
    ],
    "appointments": [
        ("patient_id", "Patient"),
        ("doctor_id", "Doctor"),
        ("date", "Appointment date"),
        ("time", "Start time  ·  24-hour"),
        ("status", "Appointment status"),
        ("reason", "Reason (optional)"),
    ],
    "doctors": [
        ("name", "Full name"),
        ("specialty", "Specialization"),
        ("phone", "Phone number"),
        ("availability", "Availability"),
    ],
    "medical": [
        ("patient_id", "Patient"),
        ("doctor_id", "Doctor"),
        ("visit", "Visit date"),
        ("diagnosis", "Diagnosis"),
        ("treatment", "Treatment"),
        ("notes", "Notes (optional)"),
    ],
    "bills": [
        ("patient_id", "Patient"),
        ("billed", "Billing date"),
        ("service", "Service"),
        ("total", "Total (ETB)"),
        ("paid", "Amount paid (ETB)"),
        ("balance", "Balance (ETB)"),
    ],
}
HINT = dict(
    name="Full name in Latin or Ethiopic script",
    phone="09…  /  07…  /  +251…",
    address="Town, subcity or street",
    specialty="e.g. Pediatrics",
    total="0.00",
    reason="Visit purpose",
)
OPTIONS = dict(gender=GENDERS, blood=BLOOD, availability=AVAILABILITY)


def choose(parent, clinic, table, callback):
    from clinic import matches
    from records import COLUMNS

    noun = "patient" if table == "patients" else "doctor"
    win = Modal(parent, "Select " + noun, 800, 505)
    win.grid_rowconfigure(2, weight=1)
    label(win, "Select a " + noun, 21, True, INK).grid(row=0, column=0, padx=23, pady=(20, 10), sticky="w")
    query = entry(win, "Search by name, ID or phone")
    query.grid(row=1, column=0, padx=23, sticky="ew")
    data = clinic.rows(table)

    def select():
        callback(tableview.one())
        win.close()

    columns = COLUMNS[table] if table == "doctors" else COLUMNS[table][:6]
    tableview = Grid(win, columns, select, single=True)
    tableview.grid(row=2, column=0, padx=23, pady=13, sticky="nsew")

    def refresh(*_):
        visible = [r for r in data if matches(r, query.get())]
        tableview.fill(
            visible, "No matching records" if data else "No records yet. Add a " + noun + " first."
        )

    query.bind("<KeyRelease>", refresh)
    refresh()
    button(win, "Select " + noun, select, "check", width=150).grid(
        row=3, column=0, padx=23, pady=(0, 20), sticky="e"
    )
    win.owner.after(100, lambda: query.focus_set() if query.winfo_exists() else None)


def duplicate_dialog(parent, app, review):
    from patient_page import details

    level = review.level
    title = {2: "Shared phone number", 3: "Possible duplicate patient", 4: "Highly similar patient record"}[
        level
    ]
    message = {
        2: "This number is already linked to another patient. Confirm that these are different people sharing a contact.",
        3: "A name and phone number or birth date match. Check the existing records before continuing.",
        4: "Open the existing patient record first. Continue only for distinct individuals and give a reason without medical details.",
    }[level]
    win = Modal(parent, title, 865, 540)
    win.answer = None
    win.grid_rowconfigure(2, weight=1)
    label(win, title, 21, True, INK).grid(row=0, column=0, sticky="w", padx=24, pady=(22, 5))
    label(win, message, 14, fg=MUTED, wraplength=780, justify="left").grid(
        row=1, column=0, sticky="w", padx=24
    )

    def view():
        details(win, app, table.one()["id"], readonly=True)

    cols = [
        ("id", "Patient ID", 110),
        ("name", "Full name", 160),
        ("dob", "Birth date", 110),
        ("age", "Age", 60),
        ("phone", "Phone", 145),
        ("registered", "Registered", 110),
    ]
    table = Grid(win, cols, view, height=4, single=True)
    table.grid(row=2, column=0, padx=24, pady=14, sticky="nsew")
    table.fill([dict(r, age=age(r["dob"])) for r in review.rows])
    table.tree.selection_set("0")
    reason = entry(win, "Override reason (required)  ·  Do not include medical information")
    error = label(win, "", 12, True, RED)
    if level == 4:
        reason.grid(row=3, column=0, padx=24, sticky="ew")
        error.grid(row=4, column=0, padx=24, sticky="w")

    def proceed():
        if level == 4 and not reason.get().strip():
            error.configure(text="Enter a reason to confirm that this is a separate patient.")
            return
        win.answer = (review.ticket, reason.get().strip())
        win.close()

    footer = frame(win)
    footer.grid(row=5, column=0, padx=24, pady=20, sticky="ew")
    footer.grid_columnconfigure(1, weight=1)
    button(footer, "View Existing Patient", view, "eye", "soft", width=193).grid(row=0, column=0)
    button(footer, "Cancel Registration", win.close, kind="outline", width=169).grid(row=0, column=2, padx=10)
    button(footer, "Confirm Different Patient and Continue", proceed, width=330).grid(row=0, column=3)
    win.wait_window()
    return win.answer


class PatientForm(c.CTkFrame):
    def __init__(self, parent, app, table="patients", original=None, patient_id=None, finish=None):
        super().__init__(parent, fg_color=CARD, corner_radius=15, border_width=1, border_color=LINE)
        self.app, self.table, self.original, self.finish = app, table, original, finish
        self.fields, self.links = {}, {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        head = frame(self)
        head.grid(row=0, column=0, padx=24, pady=(17, 6), sticky="ew")
        head.grid_columnconfigure(0, weight=1)
        title = "Patient information" if table == "patients" else "Record information"
        label(head, title, 18, True, INK).grid(row=0, column=0, sticky="w")
        hint = original["id"] if original else "ID assigned on save"
        if table == "appointments":
            duration = original["minutes"] if original else app.clinic.duration()
            hint += f"  ·  {duration} min"
        label(head, hint, 12, True, ACCENT).grid(row=0, column=1)
        self.body = c.CTkScrollableFrame(self, fg_color=CARD, corner_radius=0)
        self.body.grid(row=1, column=0, padx=(14, 6), sticky="nsew")
        self.body.grid_columnconfigure((0, 1), weight=1, uniform="fields")
        self.defaults = dict(original or {})
        if patient_id:
            self.defaults["patient_id"] = patient_id
        self.build()
        self.error = label(self, "", 12, True, RED, wraplength=670, justify="left")
        self.error.grid(row=2, column=0, padx=25, pady=(3, 1), sticky="w")
        actions = frame(self)
        actions.grid(row=3, column=0, padx=24, pady=(4, 19), sticky="ew")
        actions.grid_columnconfigure(0, weight=1)
        if table == "patients":
            person = original["registrar"] if original else app.user.full_name
            day = original["registered"] if original else date.today()
            label(actions, f"{day}  ·  {person[:24]}", 12, fg=MUTED).grid(row=0, column=0, sticky="w")
        button(actions, "Reset" if original else "Clear", self.reset, kind="outline", width=94).grid(
            row=0, column=1, padx=10
        )
        self.save_button = button(
            actions,
            "Save Changes" if original else ACTIONS[table],
            self.save,
            "check" if original else "plus",
            width=182,
        )
        self.save_button.grid(row=0, column=2)

    def reset(self):
        self.error.configure(text="")
        for item in self.body.winfo_children():
            item.destroy()
        self.links.clear()
        self.build()

    def build(self):
        for i, (key, caption) in enumerate(FIELDS[self.table]):
            cell = frame(self.body)
            cell.grid(row=i // 2, column=i % 2, padx=10, pady=(8, 5), sticky="ew")
            cell.grid_columnconfigure(0, weight=1)
            label(cell, caption, 13, True, INK).grid(row=0, column=0, columnspan=2, pady=(0, 4), sticky="w")
            default = self.defaults.get(key)
            if key in ("patient_id", "doctor_id"):
                self.link(cell, key, default)
                continue
            if key in OPTIONS or key == "status":
                options = OPTIONS.get(key, PATIENT_STATUS)
                if key == "status" and self.table == "appointments":
                    options = TRANSITIONS[self.original["status"]] if self.original else ACTIVE
                widget = combo(cell, options, default or ("" if key == "gender" else options[0]))
            elif key == "time":
                widget = combo(
                    cell,
                    [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)],
                    default or "09:00",
                    editable=True,
                )
            elif key in ("age", "balance"):
                widget = label(cell, "", 14, True, ACCENT, fg_color=SOFT, corner_radius=8, height=40)
            elif key in ("treatment", "notes"):
                widget = c.CTkTextbox(
                    cell,
                    height=86,
                    fg_color=CARD,
                    border_color=LINE,
                    border_width=1,
                    font=font(),
                    wrap="word",
                )
                widget.insert("1.0", default or "")
            else:
                isdate = key in ("dob", "visit", "billed", "date")
                widget = entry(cell, "YYYY-MM-DD" if isdate else HINT.get(key, ""))
                if isdate:
                    if key != "dob" and not default:
                        default = str(date.today())
                    button(
                        cell,
                        "",
                        lambda e=widget: calendar_picker(self, e),
                        "calendar-days",
                        "soft",
                        width=42,
                        height=40,
                    ).grid(row=1, column=1, padx=(6, 0))
                if key == "paid" and not default:
                    default = "0.00"
                if default:
                    widget.insert(0, default)
                widget.bind("<KeyRelease>", self.derive)
                widget.bind("<<Picked>>", self.derive)
            widget.grid(row=1, column=0, sticky="ew")
            self.fields[key] = widget
        self.derive()

    def link(self, cell, key, default):
        table = "patients" if key == "patient_id" else "doctors"
        display = label(
            cell, "Choose a " + table[:-1], 13, fg=MUTED, wraplength=270, justify="left", height=40
        )
        display.grid(row=1, column=0, sticky="w")

        def selected(row):
            self.links[key] = row["id"]
            value = f"{row['name']}  ·  {row['id']}"
            if table == "doctors":
                value += f"  ·  {row['specialty']}  ·  {row['availability']}"
            display.configure(text=value, text_color=INK)

        if default:
            selected(self.app.clinic.find(table, default))
        button(
            cell,
            "",
            lambda: choose(self, self.app.clinic, table, selected),
            "search",
            "soft",
            width=42,
            height=40,
        ).grid(row=1, column=1, sticky="e", padx=(5, 0))

    def derive(self, *_):
        from validation import cents, money

        if "age" in self.fields:
            try:
                years = age(self.fields["dob"].get())
                value = "Calculated from birth date" if years == "Unknown" else str(years) + " years"
            except Invalid:
                value = "Check date of birth"
            self.fields["age"].configure(text="   " + value)
        if "balance" in self.fields:
            try:
                diff = cents(self.fields["total"].get()) - cents(self.fields["paid"].get())
                value = money(diff) if diff >= 0 else "Check payment"
            except Invalid:
                value = "—"
            self.fields["balance"].configure(text="   " + value)

    def save(self):
        data = dict(self.links)
        for k, w in self.fields.items():
            if k not in ("age", "balance"):
                data[k] = w.get("1.0", "end-1c") if isinstance(w, c.CTkTextbox) else w.get()
        action = {
            "patients": "save_patient",
            "appointments": "save_appointment",
            "doctors": "save_doctor",
            "medical": "save_medical",
            "bills": "save_bill",
        }[self.table]
        approval = {}
        from database import SessionExpired

        while True:
            try:
                code = getattr(self.app.clinic, action)(data, self.original, **approval)
                break
            except DuplicateReview as review:
                answer = duplicate_dialog(self, self.app, review)
                if not answer:
                    return
                approval = dict(confirmed=answer[0], reason=answer[1])
            except SessionExpired:
                raise
            except Invalid as error:
                self.error.configure(text=str(error))
                return
        if self.finish:
            self.finish()
        else:
            self.reset()
        msg = "Updated" if self.original else "Patient registered" if self.table == "patients" else "Created"
        self.app.notify(f"{msg} successfully  ·  {code}")


def edit_dialog(parent, app, table, original=None, patient_id=None, refresh=None):
    title = "Edit " + original["id"] if original else ACTIONS[table]
    win = Modal(parent, title, 820, 575 if table != "doctors" else 410)
    win.grid_rowconfigure(0, weight=1)

    def finish():
        win.close()
        if refresh:
            refresh()
        else:
            app.refresh()

    win.form = PatientForm(win, app, table, original, patient_id, finish)
    win.form.grid(row=0, column=0, sticky="nsew")
    return win
