"""Patient records, search controls, and Treeview selection."""

from tkinter import messagebox

import customtkinter as ctk

from config import BLUE, GENDERS, GRAY, RED, STATUSES
from operations import PATIENT_COLUMNS
from ui import DataTable, button, combo, entry, secondary_button, text


class PatientRecords(ctk.CTkFrame):
    def __init__(self, parent, app, *, can_delete, on_edit, on_delete):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        header.grid_columnconfigure(0, weight=1)
        text(header, "Patient records", size=17, weight="bold").grid(row=0, column=0, sticky="w")
        self.count = text(header, "", size=12, color=GRAY)
        self.count.grid(row=0, column=1, sticky="e")

        search_row = ctk.CTkFrame(self, fg_color="transparent")
        search_row.grid(row=1, column=0, sticky="ew")
        search_row.grid_columnconfigure(0, weight=1)
        self.search = entry(search_row, width=136, placeholder_text="Search by ID, name or phone")
        self.search.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.search.bind("<Return>", lambda _event: self.refresh(notify=True))
        button(search_row, "Search", lambda: self.refresh(notify=True), width=61).grid(
            row=0, column=1, padx=(0, 6)
        )
        secondary_button(search_row, "Show all", self.show_all, width=68).grid(row=0, column=2, padx=(0, 6))
        secondary_button(search_row, "Refresh", lambda: self.refresh(preserve_selection=True), width=66).grid(
            row=0, column=3
        )

        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.grid(row=2, column=0, sticky="ew", pady=(7, 9))
        self.gender = combo(filters, ("All genders", *GENDERS), width=120, command=self._apply_filter)
        self.gender.set("All genders")
        self.gender.grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.status = combo(filters, ("All statuses", *STATUSES), width=120, command=self._apply_filter)
        self.status.set("All statuses")
        self.status.grid(row=0, column=1, sticky="w")

        self.table = DataTable(self, PATIENT_COLUMNS, selection="extended", horizontal=True, rows=7)
        self.table.grid(row=3, column=0, sticky="nsew")
        self.tree = self.table.tree
        self.tree.bind("<Double-1>", lambda event: on_edit() if self.tree.identify_row(event.y) else None)
        self.tree.bind("<<TreeviewSelect>>", self._show_selection)

        self.feedback = text(self, "", color=GRAY, size=12, anchor="w")
        self.feedback.grid(row=4, column=0, sticky="ew", pady=(3, 4))
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=5, column=0, sticky="ew")
        button(actions, "Edit selected", on_edit, color=BLUE, hover="#1D4ED8", width=88).grid(
            row=0, column=0, padx=(0, 6)
        )
        if can_delete:
            secondary_button(actions, "Select all", self.select_all, width=73).grid(
                row=0, column=1, padx=(0, 6)
            )
            secondary_button(actions, "Clear selection", self.clear_selection, width=105).grid(
                row=0, column=2, padx=(0, 6)
            )
            button(actions, "Delete selected", on_delete, color=RED, hover="#B91C1C", width=105).grid(
                row=0, column=3
            )

    def _apply_filter(self, _choice):
        self.refresh(notify=True)

    def show_all(self):
        self.search.delete(0, "end")
        self.gender.set("All genders")
        self.status.set("All statuses")
        self.refresh()

    def refresh(self, *, notify=False, preserve_selection=False):
        term = self.search.get().strip()
        gender, status = self.gender.get(), self.status.get()
        gender = gender if gender in GENDERS else None
        status = status if status in STATUSES else None
        success, records = self.app.perform(self.app.patients.search, term, gender=gender, status=status)
        if not success:
            return
        previous = set(self.tree.selection()) if preserve_selection else set()
        self.table.fill(records, id_key="patient_id")
        remaining = [item for item in self.tree.get_children() if item in previous]
        if remaining:
            self.tree.selection_set(*remaining)
        label = "patient" if len(records) == 1 else "patients"
        self.count.configure(text=f"{len(records):,} {label}")
        self._show_selection()
        if not records and (term or gender or status) and notify:
            messagebox.showinfo("No matching patients", "No patient records matched the search or filters.",
                                parent=self.app)

    def select_all(self):
        self.tree.selection_set(*self.tree.get_children())

    def clear_selection(self):
        self.tree.selection_remove(*self.tree.selection())

    def _show_selection(self, _event=None):
        selected = len(self.tree.selection())
        if not self.tree.get_children():
            label = "No patient records to display."
        elif selected:
            label = f"{selected} selected"
        else:
            label = "Select a row to edit its details."
        self.feedback.configure(text=label)
