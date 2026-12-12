"""Administrator-only staff account creation and maintenance."""

from dataclasses import asdict
from tkinter import messagebox

import customtkinter as ctk

from config import BACKGROUND, BLUE, GRAY, ROLE_LABELS, WHITE
from ui import DataTable, button, card, entry, page_heading, secondary_button, text

ACCOUNT_COLUMNS = (
    ("full_name", "Full name", 140), ("username", "Username", 105), ("role", "Role", 120),
    ("account_status", "Status", 77), ("created_at", "Created", 93),
)


class UsersPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=BACKGROUND)
        self.app = app
        self.selected_user = None
        self.accounts = {}
        self.grid_columnconfigure(0, minsize=288)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        page_heading(self, "User accounts", "Create receptionist accounts and manage staff access").grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12)
        )

        left = card(self)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 11))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=1)
        form = ctk.CTkScrollableFrame(left, fg_color=WHITE, corner_radius=10,
                                      scrollbar_fg_color=WHITE, scrollbar_button_color="#D9E5ED")
        form.grid(row=0, column=0, sticky="nsew", padx=(8, 5), pady=8)
        form.grid_columnconfigure((0, 1), weight=1)
        self.form_title = text(form, "New receptionist", size=17, weight="bold")
        self.form_title.grid(row=0, column=0, columnspan=2, padx=3, sticky="w")
        self.form_hint = text(form, "", color=GRAY, size=11, wraplength=223, justify="left")
        self.form_hint.grid(row=1, column=0, columnspan=2, sticky="w", padx=3, pady=(0, 4))

        self.full_name = self._field(form, 2, "Full name")
        self.username = self._field(form, 4, "Username")
        self.password = self._field(form, 6, "Password", show="*", placeholder_text="At least 12 characters")
        self.confirmation = self._field(form, 8, "Confirm password", show="*")

        self.primary = button(form, "Create account", self.save, width=117)
        self.primary.grid(row=10, column=0, sticky="ew", padx=3, pady=(9, 4))
        secondary_button(form, "New / Clear", self.clear, width=91).grid(
            row=10, column=1, sticky="ew", padx=3, pady=(9, 4)
        )
        self.reset_button = secondary_button(form, "Reset password", self.reset_password, width=116)
        self.reset_button.grid(row=11, column=0, sticky="ew", padx=3, pady=4)
        self.status_button = secondary_button(form, "Change status", self.change_status, width=98)
        self.status_button.grid(row=11, column=1, sticky="ew", padx=3, pady=4)

        panel = card(self)
        panel.grid(row=1, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)
        text(panel, "Staff directory", size=17, weight="bold").grid(row=0, column=0, sticky="w", padx=13, pady=(8, 3))
        search_row = ctk.CTkFrame(panel, fg_color="transparent")
        search_row.grid(row=1, column=0, sticky="ew", padx=13, pady=(0, 9))
        search_row.grid_columnconfigure(0, weight=1)
        self.search = entry(search_row, width=120, placeholder_text="Search by name or username")
        self.search.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.search.bind("<Return>", lambda _event: self.refresh())
        button(search_row, "Search", self.refresh, width=67).grid(row=0, column=1, padx=(0, 6))
        secondary_button(search_row, "Show all", self.show_all, width=70).grid(row=0, column=2)

        self.table = DataTable(panel, ACCOUNT_COLUMNS, horizontal=True, rows=8)
        self.table.grid(row=2, column=0, sticky="nsew", padx=12)
        self.table.tree.bind("<<TreeviewSelect>>", self._selection_changed)
        self.feedback = text(panel, "", color=GRAY, size=12)
        self.feedback.grid(row=3, column=0, sticky="w", padx=13, pady=(4, 8))
        self.clear()
        self.refresh()

    @staticmethod
    def _field(form, row, label, **options):
        text(form, label, size=11, weight="bold").grid(row=row, column=0, columnspan=2, sticky="w", padx=3)
        field = entry(form, **options)
        field.grid(row=row + 1, column=0, columnspan=2, sticky="ew", padx=3, pady=(0, 4))
        return field

    def clear(self):
        self.selected_user = None
        self.table.tree.selection_remove(*self.table.tree.selection())
        self._clear_fields()
        self.form_title.configure(text="New receptionist")
        self.form_hint.configure(text="Set and confirm an initial password.")
        self.primary.configure(text="Create account")
        self.reset_button.configure(state="disabled")
        self.status_button.configure(text="Change status", state="disabled")

    def _clear_fields(self):
        for field in (self.full_name, self.username, self.password, self.confirmation):
            field.delete(0, "end")

    def show_all(self):
        self.search.delete(0, "end")
        self.refresh()

    def refresh(self):
        success, accounts = self.app.perform(self.app.auth.list_users, self.search.get())
        if not success:
            return
        self.clear()
        self.accounts = {str(user.user_id): user for user in accounts}
        rows = []
        for user in accounts:
            row = asdict(user)
            row["role"] = ROLE_LABELS[user.role]
            rows.append(row)
        self.table.fill(rows, id_key="user_id")
        if rows:
            label = "staff account" if len(rows) == 1 else "staff accounts"
            self.feedback.configure(text=f"{len(rows):,} {label}")
        else:
            self.feedback.configure(text="No matching staff accounts.")

    def _selection_changed(self, _event):
        selection = self.table.tree.selection()
        if not selection:
            if self.selected_user is not None:
                self.clear()
            return
        user = self.accounts[selection[0]]
        if self.selected_user == user:
            return
        self.selected_user = user
        self._clear_fields()
        self.full_name.insert(0, user.full_name)
        self.username.insert(0, user.username)
        self.form_title.configure(text="Edit staff account")
        self.form_hint.configure(text="Enter a new password for Reset password.")
        self.primary.configure(text="Save details")
        self.reset_button.configure(state="normal")
        action = "Deactivate" if user.account_status == "Active" else "Activate"
        self.status_button.configure(text=action, state="normal")

    def save(self):
        name, username = self.full_name.get(), self.username.get()
        if self.selected_user is None:
            success, _ = self.app.perform(self.app.auth.create_receptionist, name, username,
                                          self.password.get(), self.confirmation.get())
            if success:
                self.show_all()
                messagebox.showinfo("Account created", "The receptionist account was created.", parent=self.app)
        else:
            if self.password.get() or self.confirmation.get():
                messagebox.showwarning("Password fields filled", "Use Reset password to save a new password.",
                                       parent=self.app)
                return
            success, _ = self.app.perform(self.app.auth.update_user, self.selected_user.user_id, name, username)
            if success:
                self.app.refresh_identity()
                self.refresh()
                messagebox.showinfo("Account updated", "The staff details were saved.", parent=self.app)

    def reset_password(self):
        user = self.selected_user
        if user is None:
            return
        success, _ = self.app.perform(self.app.auth.reset_password, user.user_id,
                                      self.password.get(), self.confirmation.get())
        if success:
            self.password.delete(0, "end")
            self.confirmation.delete(0, "end")
            messagebox.showinfo("Password reset", "The staff password was reset.", parent=self.app)

    def change_status(self):
        user = self.selected_user
        if user is None:
            return
        new_status = "Inactive" if user.account_status == "Active" else "Active"
        action = "Deactivate" if new_status == "Inactive" else "Activate"
        if messagebox.askyesno("Confirm account status", f"{action} {user.full_name} ({user.username})?",
                               parent=self.app, default=messagebox.NO):
            success, _ = self.app.perform(self.app.auth.set_account_status, user.user_id, new_status)
            if success:
                messagebox.showinfo("Account status updated", f"The account is now {new_status.lower()}.",
                                    parent=self.app)
                if self.app.refresh_identity():
                    self.refresh()
