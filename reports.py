"""Inclusive registration reports with daily detail and dynamic age groups."""

from datetime import date
from tkinter import filedialog

import customtkinter as c

from dashboard import chart
from ui import CARD, INK, Grid, button, calendar_picker, entry, frame, label


class ReportsPage(c.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        form = frame(self, CARD, 14, 1)
        form.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        form.grid_columnconfigure(6, weight=1)
        self.dates = []
        for i, name in enumerate(["From date", "To date"]):
            field = entry(form, name, width=130)
            field.grid(row=0, column=i * 2, padx=(10, 4), pady=16)
            button(
                form, "", lambda e=field: calendar_picker(self, e), "calendar-days", "soft", height=40
            ).grid(row=0, column=i * 2 + 1)
            self.dates.append(field)
        button(form, "Apply", self.refresh, width=76).grid(row=0, column=4, padx=(10, 0))
        button(form, "All dates", self.clear, kind="quiet").grid(row=0, column=5, sticky="w", padx=4)
        if app.clinic.admin:
            button(form, "Export CSV", self.export, "download", "outline", width=130).grid(
                row=0, column=7, padx=(2, 10)
            )
        self.metrics = label(self, "", 14, True, INK, wraplength=690, justify="left")
        self.metrics.grid(row=1, column=0, sticky="w", pady=(4, 14), padx=3)
        pane = frame(self)
        pane.grid(row=2, column=0, sticky="nsew")
        pane.grid_columnconfigure(0, weight=2, uniform="col")
        pane.grid_columnconfigure(1, weight=3, uniform="col")
        pane.grid_rowconfigure(0, weight=1)
        daily = frame(pane, CARD, 14, 1)
        daily.grid(row=0, column=0, padx=(0, 7), sticky="nsew")
        daily.grid_columnconfigure(0, weight=1)
        daily.grid_rowconfigure(1, weight=1)
        label(daily, "Daily registrations", 16, True, INK).grid(row=0, column=0, padx=19, pady=15, sticky="w")
        self.daily_table = Grid(daily, [("registered_date", "Date", 120), ("count", "Patients", 90)])
        self.daily_table.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 15))
        self.chart = frame(pane, CARD, 14, 1)
        self.chart.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self.chart.grid_columnconfigure(0, weight=1)
        self.chart.grid_rowconfigure(1, weight=1)
        label(self.chart, "Age distribution", 16, True, INK).grid(
            row=0, column=0, padx=19, pady=15, sticky="w"
        )
        self.refresh()

    def clear(self):
        for e in self.dates:
            e.delete(0, "end")
        self.refresh()

    def refresh(self):
        stats, rows = self.app.reports.statistics(*(e.get() for e in self.dates))
        self.metrics.configure(
            text="    ".join(
                f"{name.title()}   {stats[name]:,}"
                for name in ("total", "active", "inactive", "male", "female", "other")
            )
        )
        self.daily_table.fill(rows, "No registrations in this period")
        values = [v for k, v in stats.items() if k.startswith("age_")]
        chart(self.chart, values, ["0–12", "13–17", "18–39", "40–59", "60+", "Unknown"], bar=True)

    def export(self):
        self.refresh()
        path = filedialog.asksaveasfilename(
            parent=self,
            title="KERGA — Export patient registrations",
            initialfile=f"KERGA-Patients-{date.today()}.csv",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if path:
            count = self.app.reports.export(path, *(e.get() for e in self.dates))
            self.app.notify(f"Exported {count} patient records")
