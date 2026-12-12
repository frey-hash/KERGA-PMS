"""Patient reports and the administrator CSV export workflow."""

from datetime import date
from tkinter import filedialog, messagebox

import customtkinter as ctk

from config import ADMIN, BACKGROUND, BLUE, GRAY, TEAL_DARK
from operations import AGE_GROUPS
from ui import DataTable, button, card, entry, page_heading, secondary_button, stat_card, text

BREAKDOWN = (
    ("Gender", (("Male", "male"), ("Female", "female"), ("Other", "other"))),
    ("Age groups", tuple(zip(AGE_GROUPS, ("age_0_12", "age_13_17", "age_18_39",
                                          "age_40_59", "age_60_plus")))),
)


class ReportsPage(ctk.CTkFrame):
    def __init__(self, parent, app, user):
        super().__init__(parent, fg_color=BACKGROUND)
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        page_heading(self, "Reports", "Review registrations, demographics and patient status").grid(
            row=0, column=0, sticky="ew", pady=(0, 12)
        )

        filters = card(self)
        filters.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        filters.grid_columnconfigure(3, weight=1)
        self.start = self._date_field(filters, "From date", 0)
        self.end = self._date_field(filters, "To date", 1)
        button(filters, "Refresh reports", self.refresh, width=110).grid(
            row=1, column=2, padx=(2, 6), pady=(0, 10), sticky="w"
        )
        secondary_button(filters, "Clear dates", self.clear_dates, width=90).grid(
            row=1, column=3, padx=(0, 6), pady=(0, 10), sticky="w"
        )
        if user.role == ADMIN:
            button(filters, "Export CSV", self.export, width=95, color=BLUE, hover="#1D4ED8").grid(
                row=1, column=4, padx=12, pady=(0, 10), sticky="e"
            )

        self.results = ctk.CTkFrame(self, fg_color="transparent")
        self.results.grid(row=2, column=0, sticky="nsew")
        self.results.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="totals")
        self.results.grid_rowconfigure(1, weight=1)
        self.refresh()

    def _date_field(self, parent, label, column):
        text(parent, label, size=11, weight="bold").grid(
            row=0, column=column, padx=(12, 6), pady=(5, 0), sticky="w"
        )
        field = entry(parent, width=133, placeholder_text="YYYY-MM-DD")
        field.grid(row=1, column=column, padx=(12, 6), pady=(0, 10), sticky="w")
        field.bind("<Return>", lambda _event: self.refresh())
        return field

    def refresh(self):
        success, result = self.app.perform(self.app.reports.statistics, self.start.get(), self.end.get())
        if not success:
            return False
        stats, daily = result
        for widget in self.results.winfo_children():
            widget.destroy()
        for column, (label, key) in enumerate((
            ("Total patients", "total"), ("Active patients", "active"),
            ("Inactive patients", "inactive"), ("Registered today", "today"),
        )):
            stat_card(self.results, label, stats[key], BLUE if key == "today" else TEAL_DARK).grid(
                row=0, column=column, sticky="nsew", padx=(0, 8) if column < 3 else 0, pady=(0, 10)
            )

        breakdown = card(self.results)
        breakdown.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=(0, 8))
        breakdown.grid_columnconfigure((0, 1), weight=1, uniform="breakdown")
        for column, (title, values) in enumerate(BREAKDOWN):
            section = ctk.CTkFrame(breakdown, fg_color="transparent")
            section.grid(row=0, column=column, sticky="nsew", padx=13, pady=10)
            section.grid_columnconfigure(0, weight=1)
            text(section, title, size=15, weight="bold").grid(row=0, column=0, columnspan=2, sticky="w")
            for row, (label, key) in enumerate(values, start=1):
                text(section, label, color=GRAY).grid(row=row, column=0, sticky="w", pady=1)
                text(section, f"{stats[key]:,}", weight="bold").grid(row=row, column=1, sticky="e", pady=1)

        panel = card(self.results)
        panel.grid(row=1, column=2, columnspan=2, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)
        text(panel, "Daily registrations", size=15, weight="bold").grid(
            row=0, column=0, sticky="w", padx=13, pady=(10, 5)
        )
        self.daily_table = DataTable(panel, (("registered_date", "Date", 130),
                                            ("count", "Patients", 95)), selection="none", rows=5)
        self.daily_table.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        self.daily_table.fill(daily)
        if not daily:
            text(panel, "No registrations in this date range.", color=GRAY).grid(
                row=2, column=0, sticky="w", padx=13, pady=(0, 8)
            )
        return True

    def clear_dates(self):
        self.start.delete(0, "end")
        self.end.delete(0, "end")
        self.refresh()

    def export(self):
        if not self.refresh():
            return
        filename = filedialog.asksaveasfilename(
            parent=self.app, title="Export patient records", defaultextension=".csv",
            initialfile=f"carepoint-patients-{date.today().isoformat()}.csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if filename:
            success, count = self.app.perform(self.app.reports.export, filename, self.start.get(), self.end.get())
            if success:
                label = "patient record" if count == 1 else "patient records"
                messagebox.showinfo("Export complete", f"Exported {count:,} {label} to CSV.", parent=self.app)
