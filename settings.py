"""Local preferences, backup and booking defaults."""

from datetime import date
from tkinter import filedialog

import customtkinter as c

from ui import CARD, INK, MUTED, TEXT_SIZES, button, combo, dark, frame, icon, label


class Settings(c.CTkScrollableFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        def option(idx, ico, title, note):
            block = frame(self, CARD, 15, 1)
            block.grid(row=idx, column=0, sticky="ew", pady=(0, 13))
            block.grid_columnconfigure(1, weight=1)
            label(block, "", image=icon(ico, "accent", 25)).grid(row=0, column=0, rowspan=2, padx=20)
            label(block, title, 15, True, INK).grid(row=0, column=1, pady=(18, 2), sticky="w")
            label(block, note, 12, fg=MUTED, wraplength=440, justify="left").grid(
                row=1, column=1, pady=(0, 18), sticky="w"
            )
            return block

        theme = option(0, "moon", "Appearance", "Choose a light or dark workspace for this device.")
        combo(theme, ["Light", "Dark"], "Dark" if dark() else "Light", app.theme).grid(
            row=0, column=2, rowspan=2, padx=20
        )
        text = option(
            1, "list-filter", "Text size", "Adjust text in forms, menus, tables and charts on this device."
        )
        self.text_size = combo(text, tuple(TEXT_SIZES), app.pref["text_size"], app.resize_text)
        self.text_size.grid(row=0, column=2, rowspan=2, padx=20)
        security = option(
            2,
            "lock-keyhole",
            "Session lock",
            "Lock this workstation before stepping away. Sign in again to resume.",
        )
        button(security, "Lock now", app.lock, "lock-keyhole", "soft", width=148).grid(
            row=0, column=2, rowspan=2, padx=20
        )
        if app.clinic.admin:
            slot = option(
                3,
                "clock-3",
                "Appointment duration",
                "Minutes per new booking. Existing bookings keep their saved duration.",
            )

            def set_duration(value):
                app.clinic.change_duration(value)
                app.notify("Appointment duration updated")

            combo(
                slot,
                ["10", "15", "20", "30", "45", "60", "90", "120"],
                str(app.clinic.duration()),
                set_duration,
            ).grid(row=0, column=2, rowspan=2, padx=20)
            backup = option(
                4,
                "database-backup",
                "Back up database",
                "Includes confidential information. Choose a protected folder and a new filename.",
            )

            def save():
                dest = filedialog.asksaveasfilename(
                    parent=app,
                    title="KERGA — Save backup",
                    initialfile=f"KERGA-backup-{date.today()}.db",
                    defaultextension=".db",
                    filetypes=[("SQLite database", "*.db")],
                )
                if dest:
                    app.clinic.backup(dest)
                    app.notify("Database backup verified")

            button(backup, "Back up", save, "download", "soft", width=148).grid(
                row=0, column=2, rowspan=2, padx=20
            )
