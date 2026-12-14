"""Local preferences, backup and booking defaults."""

from datetime import datetime
from tkinter import filedialog

import customtkinter as c

from config import ROLE_LABELS, SLOGAN, TIMEOUTS, VERSION
from ui import (
    ACCENT,
    CARD,
    INK,
    MUTED,
    TEXT_SIZES,
    Modal,
    art,
    button,
    combo,
    confirm,
    entry,
    frame,
    icon,
    label,
)


class Settings(c.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(0, weight=1)
        scroll = c.CTkScrollableFrame(self, fg_color="transparent")
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)

        def option(idx, ico, title, note):
            block = frame(scroll, CARD, 15, 1)
            block.grid(row=idx + 1, column=0, sticky="ew", pady=(0, 13))
            block.grid_columnconfigure(1, weight=1)
            label(block, "", image=icon(ico, "accent", 25)).grid(row=0, column=0, rowspan=2, padx=20)
            label(block, title, 15, True, INK).grid(row=0, column=1, pady=(18, 2), sticky="w")
            label(block, note, 12, fg=MUTED, wraplength=440, justify="left").grid(
                row=1, column=1, pady=(0, 18), sticky="w"
            )
            return block

        theme = option(0, "moon", "Appearance", "Choose a theme or follow the operating system.")
        combo(theme, ["Light", "Dark", "System"], app.pref["theme"], app.theme).grid(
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

            def reset(clear=False):
                from samples import reset_demo

                verb = "Clear" if clear else "Reset"
                question = "Remove ALL demo clinical and billing records, doctors, patients and bookings, including your edits? Accounts stay. A backup will be saved."
                if not clear:
                    question += " Fresh fictional examples will replace them."
                if confirm(app, verb + " demo data?", question, verb, True):
                    reset_demo(app.clinic, clear=clear, confirmed=True)
                    app.success(
                        "Demo cleared" if clear else "Examples restored",
                        "A safety copy was saved beside the demo database.",
                    )

            def switch():
                if confirm(
                    app,
                    "Switch workspace?",
                    "This signs you out and opens a separate database. Its users and records are independent.",
                    "Switch",
                ):
                    app.switch_workspace()

            if app.database.is_demo:
                samples = option(
                    -1,
                    "refresh-cw",
                    "Ethiopian demo data",
                    "Reset restores the examples. Clear leaves the demo empty. Both replace ALL demo records and keep accounts.",
                )
                self.reset_button = button(samples, "Reset examples", reset, kind="soft", width=162)
                self.reset_button.grid(row=0, column=2, padx=18, pady=(12, 2))
                button(samples, "Clear demo", lambda: reset(True), kind="quiet", height=33).grid(
                    row=1, column=2, padx=18, pady=(0, 10)
                )
            space = option(
                9,
                "database-backup",
                "Separate workspaces",
                "Open a separate standard database or the Ethiopian demo. Each has its own administrator.",
            )
            button(
                space,
                "Open standard" if app.database.is_demo else "Open demo",
                switch,
                kind="outline",
                width=150,
            ).grid(row=0, column=2, rowspan=2, padx=20)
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
                    initialfile=f"KERGA-backup-{datetime.now():%Y%m%d-%H%M%S}.db",
                    defaultextension=".db",
                    filetypes=[("SQLite database", "*.db")],
                )
                if dest and app.user:
                    app.clinic.backup(dest)
                    app.success("Backup verified", "A consistent copy of your database has been saved.")

            button(backup, "Back up", save, "download", "soft", width=148).grid(
                row=0, column=2, rowspan=2, padx=20
            )

            def update_timeout(minutes):
                app.clinic.set_timeout(minutes)
                app.idle_seconds = 60 * int(minutes)
                app.notify("Inactivity timeout updated")

            timeout = option(
                5, "clock-3", "Inactivity timeout", "Minutes before automatic lock for all users."
            )
            combo(timeout, TIMEOUTS, str(app.clinic.timeout()), update_timeout).grid(
                row=0, column=2, rowspan=2, padx=20
            )
            storage = option(6, "database-backup", "Restore database", str(app.database.path))

            def restore():
                path = filedialog.askopenfilename(
                    parent=app,
                    title="Choose a KERGA 2.0 backup",
                    filetypes=[("Database", "*.db *.bak *.sqlite"), ("All files", "*")],
                )
                if path and app.user:
                    credentials(app, path)

            button(storage, "Restore…", restore, kind="outline", width=148).grid(
                row=0, column=2, rowspan=2, padx=20
            )

            from team import edit_team

            plan = option(
                10,
                "users",
                "Presentation team",
                "Edit student names and exchange proposed responsibilities for the class demonstration.",
            )
            button(plan, "Edit team", lambda: edit_team(app), kind="soft", width=150).grid(
                row=0, column=2, rowspan=2, padx=20
            )

        account = option(
            7, "user-round", app.user.full_name, app.user.username + "   ·   " + ROLE_LABELS[app.user.role]
        )
        button(account, "Change password", lambda: credentials(app), kind="soft", width=164).grid(
            row=0, column=2, padx=20, pady=(10, 3)
        )
        button(account, "Log out", app.logout, kind="quiet", height=32).grid(row=1, column=2, pady=(0, 8))
        about = option(
            8,
            "shield-check",
            f"KERGA PMS   ·   {VERSION}",
            SLOGAN
            + "\nOffline patient management for Wolkite University, Software Engineering · Computer Programming with Python.\nPython, CustomTkinter, Tk, SQLite, Pillow and Matplotlib.",
        )
        label(about, "", image=art("logo-transparent", 84, 74)).grid(row=0, column=2, rowspan=2, padx=52)


def credentials(app, backup=None):
    """Collect the current password, then ask separately before replacement."""
    win = Modal(app, "Restore database" if backup else "Change password", 510, 440)
    title = "Restore database" if backup else "Change your password"
    label(win, title, 21, True, INK).grid(row=0, column=0, sticky="w", padx=26, pady=(22, 10))
    note = (
        "All current records, users and logs will be replaced. KERGA will save a recovery copy and sign you out. Use the restored account next.\n"
        + str(backup)
        if backup
        else "Use at least 12 characters. You will sign in again."
    )
    label(win, note, 12, fg=MUTED, wraplength=445, justify="left").grid(
        row=1, column=0, padx=26, pady=(2, 14), sticky="w"
    )
    fields = []
    names = ["Current password"] if backup else ["Current password", "New password", "Confirm new password"]
    for i, name in enumerate(names):
        field = entry(win, name, show="•")
        field.grid(row=i + 2, column=0, padx=26, pady=7, sticky="ew")
        fields.append(field)

    def save():
        if backup:
            if not confirm(
                win,
                "Replace current data?",
                "This restores the selected database and replaces the current records and accounts. A safety copy will be created.",
                "Replace",
                True,
            ):
                return
            safety = app.clinic.restore(backup, fields[0].get(), confirmed=True)
            message = "Database restored. Safety copy: " + safety.name
        else:
            app.auth.change_password(*(item.get() for item in fields))
            message = "Password changed. Please sign in again."
        win.close()
        app.clinic = None
        app.logout()
        app.screen.error.configure(text=message, text_color=ACCENT)

    button(win, "Review replacement" if backup else "Change password", save).grid(
        row=5, column=0, padx=26, pady=20, sticky="ew"
    )
    return win
