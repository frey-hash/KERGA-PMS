"""The registration form, also used to edit an existing patient."""

from datetime import date

import customtkinter as ctk

from config import BLOOD_GROUPS, BLUE, GENDERS, GRAY, STATUSES, TEAL, TEAL_DARK, WHITE
from ui import button, combo, entry, secondary_button, text


class PatientForm(ctk.CTkScrollableFrame):
    def __init__(self, parent, on_save):
        super().__init__(parent, fg_color=WHITE, corner_radius=10,
                         scrollbar_fg_color=WHITE, scrollbar_button_color="#D9E5ED")
        self.on_save = on_save
        self.editing_id = None
        self.grid_columnconfigure((0, 1), weight=1, uniform="fields")
        self.title = text(self, "", size=17, weight="bold")
        self.title.grid(row=0, column=0, columnspan=2, sticky="w", padx=4)
        text(self, "Required fields are marked with *.", color=GRAY, size=11).grid(
            row=1, column=0, columnspan=2, sticky="w", padx=4, pady=(0, 2)
        )

        self.fields = {
            "patient_id": self._field(2, 0, "Patient ID *"),
            "age": self._field(2, 1, "Age *"),
            "full_name": self._field(3, 0, "Full name *", span=2),
            "gender": self._field(4, 0, "Gender *", values=("Select gender", *GENDERS)),
            "blood_group": self._field(4, 1, "Blood group", values=BLOOD_GROUPS),
            "phone": self._field(5, 0, "Phone number *", span=2),
            "address": self._field(6, 0, "Address *", span=2),
            "status": self._field(7, 0, "Status", values=STATUSES),
        }
        self.registration_date = self._field(7, 1, "Registration date")
        self.save_button = button(self, "Register", self._save, width=72)
        self.save_button.grid(row=16, column=0, sticky="ew", padx=4, pady=(11, 4))
        self.clear_button = secondary_button(self, "Clear", self.clear, width=66)
        self.clear_button.grid(row=16, column=1, sticky="ew", padx=4, pady=(11, 4))
        self.clear()

    def _field(self, row, column, label, *, values=None, span=1):
        text(self, label, size=11, weight="bold").grid(
            row=row * 2, column=column, columnspan=span, sticky="w", padx=4
        )
        field = combo(self, values, width=110) if values else entry(self, width=105)
        field.grid(row=row * 2 + 1, column=column, columnspan=span, sticky="ew", padx=4, pady=(0, 3))
        return field

    @staticmethod
    def _set_text(field, value, *, readonly=False):
        field.configure(state="normal")
        field.delete(0, "end")
        field.insert(0, value)
        if readonly:
            field.configure(state="readonly")

    def clear(self):
        self.editing_id = None
        for key, default in (("gender", "Select gender"), ("blood_group", "Unknown"), ("status", "Active")):
            self.fields[key].set(default)
        for key in ("patient_id", "age", "full_name", "phone", "address"):
            self._set_text(self.fields[key], "")
        self._set_text(self.registration_date, date.today().isoformat(), readonly=True)
        self.title.configure(text="Register a patient")
        self.save_button.configure(text="Register", fg_color=TEAL, hover_color=TEAL_DARK)
        self.clear_button.configure(text="Clear")

    def load(self, patient):
        self.editing_id = patient["patient_id"]
        for key, field in self.fields.items():
            if isinstance(field, ctk.CTkComboBox):
                field.set(patient[key])
            else:
                self._set_text(field, str(patient[key]), readonly=key == "patient_id")
        self._set_text(self.registration_date, patient["registered_date"], readonly=True)
        self.title.configure(text="Edit patient details")
        self.save_button.configure(text="Save changes", fg_color=BLUE, hover_color="#1D4ED8")
        self.clear_button.configure(text="Cancel edit")

    def _save(self):
        self.on_save(self.editing_id, {key: field.get() for key, field in self.fields.items()})
