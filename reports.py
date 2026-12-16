"""Inclusive registration reports with daily detail and dynamic age groups."""

from datetime import date, timedelta
from tkinter import filedialog

import customtkinter as c

from analytics import SUMS
from dashboard import chart
from ui import CARD, INK, Grid, button, calendar_picker, combo, entry, frame, label


class ReportsPage(c.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        form = frame(self, CARD, 14, 1)
        form.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        form.grid_columnconfigure(6, weight=1)
        self.kind = combo(
            form, ["Patient registrations"] + app.clinic.report_names(), command=self.refresh, width=280
        )
        self.kind.grid(row=0, column=0, columnspan=3, sticky="ew", padx=(10, 0), pady=(11, 0))
        shortcuts = frame(form)
        shortcuts.grid(row=0, column=3, columnspan=5, sticky="e", padx=10, pady=(11, 0))
        for i, caption in enumerate(["Today", "This week", "This month"]):
            button(
                shortcuts, caption, lambda value=i: self.preset(value), kind="soft", size=12, height=35
            ).grid(row=0, column=i, padx=(5, 0))
        self.dates = []
        for i, name in enumerate(["From date", "To date"]):
            field = entry(form, name, width=130)
            field.grid(row=1, column=i * 2, padx=(10, 4), pady=10)
            button(
                form, "", lambda e=field: calendar_picker(self, e), "calendar-days", "soft", height=40
            ).grid(row=1, column=i * 2 + 1)
            self.dates.append(field)
        button(form, "Refresh", self.refresh, width=89).grid(row=1, column=4, padx=(10, 0))
        button(form, "All dates", self.clear, kind="quiet").grid(row=1, column=5, sticky="w", padx=4)
        if app.clinic.admin:
            button(form, "Export CSV", self.export, "download", "outline", width=130).grid(
                row=1, column=7, padx=(2, 10)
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
        self.daily = daily
        self.title = label(daily, "Daily registrations", 15, True, INK, wraplength=245, justify="left")
        self.title.grid(row=0, column=0, padx=16, pady=10, sticky="w")
        self.daily_table = Grid(daily, [("registered_date", "Date", 120), ("count", "Patients", 90)])
        self.daily_table.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 15))
        self.chart = frame(pane, CARD, 14, 1)
        self.chart.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self.chart.grid_columnconfigure(0, weight=1)
        self.chart.grid_rowconfigure(1, weight=1)
        self.chart_title = label(self.chart, "Age distribution", 15, True, INK)
        self.chart_title.grid(row=0, column=0, padx=19, pady=15, sticky="w")
        self.refresh()

    def preset(self, selection):
        today = date.today()
        start = [today, today - timedelta(days=today.weekday()), today.replace(day=1)][selection]
        for field, value in zip(self.dates, [start, today]):
            field.delete(0, "end")
            field.insert(0, str(value))
        self.refresh()

    def clear(self):
        for e in self.dates:
            e.delete(0, "end")
        self.refresh()

    def refresh(self, *_):
        title = self.kind.get()
        dates = [field.get() for field in self.dates]
        if title != "Patient registrations":
            rows, total = self.app.clinic.grouped(title, *dates)
            unit = "ETB" if title in SUMS else "Count"
            self.title.configure(text=title)
            self.metrics.configure(text=f"Total   {total}   {unit if unit == 'ETB' else ''}")
            self.daily_table.destroy()
            self.daily_table = Grid(self.daily, [("category", "Group", 140), ("amount", unit, 100)])
            self.daily_table.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
            self.daily_table.fill(rows, "No matching records")
            self.chart_title.configure(text="Last five groups" if len(rows) > 5 else "Breakdown")
            names = []
            for row in rows[-5:]:
                name = row["category"]
                names.append(name[5:] if len(name) == 10 and name[4] == "-" else name)
            chart(self.chart, [float(row["amount"]) for row in rows[-5:]], names, True)
            return
        stats, rows = self.app.reports.statistics(*dates)
        self.title.configure(text="Daily registrations")
        self.chart_title.configure(text="Age distribution")
        if self.daily_table.columns[0][0] != "registered_date":
            self.daily_table.destroy()
            self.daily_table = Grid(self.daily, [("registered_date", "Date", 120), ("count", "Patients", 90)])
            self.daily_table.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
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
            title="KERGA — Export " + self.kind.get(),
            initialfile=f"KERGA-Report-{date.today()}.csv",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if path and self.app.user:
            dates = [field.get() for field in self.dates]
            if self.kind.get() == "Patient registrations":
                count = self.app.reports.export(path, *dates)
            else:
                count = self.app.reports.export_group(path, self.kind.get(), *dates)
            self.app.notify(f"Exported {count} rows")
