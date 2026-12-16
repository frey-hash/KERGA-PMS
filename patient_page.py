"""Patient overview and role-aware linked history."""

import customtkinter as c

from config import NAV
from records import COLUMNS
from registration import edit_dialog
from ui import ACCENT, BG, CARD, INK, MUTED, SOFT, Grid, Modal, button, font, frame, label


def info(parent, fields):
    panel = c.CTkScrollableFrame(parent, fg_color=CARD)
    panel.grid(row=0, column=0, sticky="nsew")
    panel.grid_columnconfigure((0, 1), weight=1, uniform="pair")
    for i, (name, value) in enumerate(fields):
        box = frame(panel, BG, 10)
        box.grid(row=i // 2, column=i % 2, sticky="nsew", padx=7, pady=4)
        label(box, name, 12, fg=MUTED).grid(row=0, column=0, sticky="w", padx=15, pady=(7, 1))
        label(
            box,
            str(value if value not in (None, "") else "Unknown"),
            14,
            True,
            INK,
            wraplength=335,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=15, pady=(0, 8))


def record_view(parent, app, table, row):
    win = Modal(parent, NAV[table][0], 815, 520)
    win.grid_rowconfigure(1, weight=1)
    label(win, NAV[table][0] + "   ·   " + str(row["id"]), 20, True, INK).grid(
        row=0, column=0, padx=24, pady=20, sticky="w"
    )
    pane = frame(win)
    pane.grid(row=1, column=0, padx=12, sticky="nsew")
    pane.grid_rowconfigure(0, weight=1)
    pane.grid_columnconfigure(0, weight=1)
    extra = (
        ["patient_id", "doctor_id", "created_by", "created", "updated"]
        if table in ("appointments", "medical", "bills")
        else []
    )
    fields = [(title, row[k]) for k, title, _ in COLUMNS[table]] + [
        (k.replace("_", " ").title(), row[k]) for k in extra if k in row
    ]
    info(pane, fields)
    footer = frame(win)
    footer.grid(row=2, column=0, padx=24, pady=20, sticky="e")
    if table == "bills":
        from billing import receipt

        button(footer, "Receipt", lambda: receipt(win, app, row["id"]), kind="soft").grid(
            row=0, column=2, padx=10
        )
    if row.get("patient_id"):
        button(
            footer,
            "Open Patient",
            lambda: details(win, app, row["patient_id"]),
            "users",
            "soft",
            width=153,
        ).grid(row=0, column=0, padx=10)
    button(footer, "Close", win.close, kind="outline").grid(row=0, column=1)
    return win


def details(parent, app, code, readonly=False):
    win = Modal(parent, "Patient details", 920, 610)
    win.grid_rowconfigure(1, weight=1)
    header = frame(win)
    header.grid(row=0, column=0, sticky="ew", padx=25, pady=(18, 2))
    header.grid_columnconfigure(0, weight=1)
    heading = label(header, "", 21, True, INK, wraplength=630, justify="left")
    heading.grid(row=0, column=0, sticky="w")
    badge = label(
        header, "", 13, True, ACCENT, fg_color=SOFT, corner_radius=16, height=33, width=106, anchor="center"
    )
    badge.grid(row=0, column=1)
    tabs = c.CTkTabview(
        win,
        segmented_button_font=font(12, True),
        fg_color=CARD,
        segmented_button_selected_color=("#9AE1D7", "#087E75"),
        segmented_button_selected_hover_color="#08776B",
        segmented_button_unselected_color=SOFT,
        segmented_button_unselected_hover_color=SOFT,
        segmented_button_fg_color=SOFT,
        text_color=INK,
        anchor="nw",
    )
    tabs.grid(row=1, column=0, sticky="nsew", padx=17)
    win.tabs = tabs
    names = {
        "patients": "Overview",
        "appointments": "Appointments",
        "medical": "Medical History",
        "bills": "Billing History",
    }
    for table, name in names.items():
        if table == "patients" or not readonly and app.clinic.allowed(table):
            tab = tabs.add(name)
            tab.grid_rowconfigure(0, weight=1)
            tab.grid_columnconfigure(0, weight=1)

    def load():
        win.record = row = app.clinic.find("patients", code)
        heading.configure(text=row["name"] + "   ·   " + code)
        badge.configure(text=row["status"])
        overview = tabs.tab("Overview")
        for widget in overview.winfo_children():
            widget.destroy()
        fields = [(title, row[k]) for k, title, _ in COLUMNS["patients"] if k not in ("id", "name")]
        if row["legacy_age"] is not None:
            fields.append(("Historical age at migration", row["legacy_age"]))
        info(overview, fields)
        if readonly:
            return
        for table, name in list(names.items())[1:]:
            if app.clinic.allowed(table):
                tab = tabs.tab(name)
                for widget in tab.winfo_children():
                    widget.destroy()

                def open_row(t=table, area=tab):
                    record_view(win, app, t, area.gridview.one())

                grid = tab.gridview = Grid(
                    tab, [col for col in COLUMNS[table] if col[0] != "patient"], open_row, single=True
                )
                grid.grid(row=0, column=0, sticky="nsew", pady=(15, 0))
                grid.fill(app.clinic.rows(table, code), "No " + name.lower() + " yet")

    load()

    def refresh():
        load()
        app.refresh()

    controls = frame(win)
    controls.grid(row=2, column=0, padx=24, pady=18, sticky="ew")
    controls.grid_columnconfigure(5, weight=1)
    if not readonly:
        for i, (table, caption) in enumerate(
            [
                ("patients", "Edit Patient"),
                ("appointments", "Schedule Appointment"),
                ("medical", "Add Medical Record"),
                ("bills", "Create Bill"),
            ]
        ):
            if app.clinic.allowed(table, True):

                def action(t=table):
                    edit_dialog(win, app, t, win.record if t == "patients" else None, code, refresh)

                button(controls, caption, action, kind="blue" if i == 0 else "soft", width=120, size=12).grid(
                    row=0, column=i, padx=(0, 8)
                )

    def back():
        win.close()
        if not readonly and app.destination != "patients":
            app.navigate("patients")

    button(controls, "Close" if readonly else "Back to Records", back, kind="outline", width=138).grid(
        row=0, column=6
    )
    return win
