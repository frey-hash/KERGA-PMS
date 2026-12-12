"""Dashboard driven by current patient records."""

import customtkinter as ctk

from config import BACKGROUND, BLUE, GRAY, TEAL_DARK
from ui import DataTable, card, page_heading, secondary_button, stat_card, text

RECENT_COLUMNS = (
    ("patient_id", "Patient ID", 95), ("full_name", "Full name", 170),
    ("gender", "Gender", 80), ("status", "Status", 86),
    ("registered_date", "Registration date", 130),
)


class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BACKGROUND)
        self.grid_columnconfigure((0, 1, 2), weight=1, uniform="metrics")
        self.grid_rowconfigure(3, weight=1)
        page_heading(self, "Dashboard", "Patient registrations and current record status").grid(
            row=0, column=0, columnspan=3, sticky="ew", pady=(0, 13)
        )
        success, data = app.perform(app.patients.dashboard)
        if not success:
            return
        stats, recent = data
        metrics = (
            ("Registered patients", "total", TEAL_DARK),
            ("Registered today", "today", BLUE),
            ("Active patients", "active", TEAL_DARK),
            ("Male patients", "male", BLUE),
            ("Female patients", "female", BLUE),
            ("Inactive patients", "inactive", GRAY),
        )
        for index, (label, key, color) in enumerate(metrics):
            stat_card(self, label, stats[key], color).grid(
                row=1 + index // 3, column=index % 3, sticky="nsew", padx=(0, 8) if index % 3 < 2 else 0,
                pady=(0, 8)
            )

        panel = card(self)
        panel.grid(row=3, column=0, columnspan=3, sticky="nsew", pady=(6, 0))
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)
        text(panel, "Recent registrations", size=17, weight="bold").grid(
            row=0, column=0, padx=15, pady=10, sticky="w"
        )
        secondary_button(panel, "Manage patients", lambda: app.navigate("Manage Patients"), width=118).grid(
            row=0, column=1, padx=(0, 15), pady=9, sticky="e"
        )
        self.recent_table = DataTable(panel, RECENT_COLUMNS, selection="none", rows=5)
        self.recent_table.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=14, pady=(0, 12))
        self.recent_table.fill(recent)
        if not recent:
            text(panel, "No patients registered yet.", color=GRAY).grid(
                row=2, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 10)
            )
