"""Combine registration, patient records, editing and deletion in one page."""

from tkinter import messagebox

import customtkinter as ctk

from config import ADMIN, BACKGROUND
from records import PatientRecords
from registration import PatientForm
from ui import card, page_heading


class PatientPage(ctk.CTkFrame):
    def __init__(self, parent, app, user):
        super().__init__(parent, fg_color=BACKGROUND)
        self.app = app
        self.grid_columnconfigure(0, minsize=315)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        page_heading(self, "Manage patients", "Register patients and maintain existing records").grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12)
        )
        form_card = card(self)
        form_card.grid(row=1, column=0, sticky="nsew", padx=(0, 11))
        form_card.grid_columnconfigure(0, weight=1)
        form_card.grid_rowconfigure(0, weight=1)
        self.form = PatientForm(form_card, self.save_patient)
        self.form.grid(row=0, column=0, sticky="nsew", padx=(8, 5), pady=8)

        record_card = card(self)
        record_card.grid(row=1, column=1, sticky="nsew")
        record_card.grid_columnconfigure(0, weight=1)
        record_card.grid_rowconfigure(0, weight=1)
        self.records = PatientRecords(record_card, app, can_delete=user.role == ADMIN,
                                      on_edit=self.edit_selected, on_delete=self.delete_selected)
        self.records.grid(row=0, column=0, sticky="nsew", padx=12, pady=9)
        self.records.refresh()

    def edit_selected(self):
        selected = self.records.tree.selection()
        if len(selected) != 1:
            messagebox.showwarning("Select a patient", "Select exactly one patient record to edit.", parent=self.app)
            return
        success, patient = self.app.perform(self.app.patients.get, selected[0])
        if success:
            self.form.load(patient)

    def save_patient(self, editing_id, fields):
        if editing_id is None:
            success, patient_id = self.app.perform(self.app.patients.register, fields)
            if success:
                self.records.show_all()
                self.form.clear()
                messagebox.showinfo("Patient registered", f"Patient {patient_id} was registered successfully.",
                                    parent=self.app)
            return
        if self.records.tree.selection() != (editing_id,):
            messagebox.showwarning("Select the patient being edited",
                                   "Select only the patient whose details are in the form.", parent=self.app)
            return
        success, _ = self.app.perform(self.app.patients.update, editing_id, fields)
        if success:
            self.records.refresh()
            self.form.clear()
            messagebox.showinfo("Patient updated", f"Patient {editing_id} was updated successfully.", parent=self.app)

    def delete_selected(self):
        selected = self.records.tree.selection()
        count = len(selected)
        if not count:
            messagebox.showwarning("Select patients", "Select at least one patient record to delete.", parent=self.app)
            return
        if count == 1:
            name = self.records.tree.set(selected[0], "full_name")
            prompt = f"Delete {name} ({selected[0]})? This permanently removes the patient record."
        else:
            prompt = f"Delete the {count} selected patient records? This permanently removes those records."
        if not messagebox.askyesno("Confirm patient deletion", prompt, parent=self.app, default=messagebox.NO):
            return
        success, deleted = self.app.perform(self.app.patients.delete, selected)
        if success:
            if self.form.editing_id in selected:
                self.form.clear()
            self.records.refresh()
            label = "patient record" if deleted == 1 else "patient records"
            messagebox.showinfo("Deletion complete", f"Deleted {deleted} {label}.", parent=self.app)
