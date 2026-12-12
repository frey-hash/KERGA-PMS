"""Login and first-time administrator setup screens."""

import customtkinter as ctk

from config import APP_NAME, BACKGROUND, GRAY, NAVY, NAVY_DARK, TEAL_DARK, WHITE
from ui import brand, button, card, entry, font, text


class LoginPage(ctk.CTkFrame):
    def __init__(self, parent, app, *, setup=False):
        super().__init__(parent, fg_color=BACKGROUND)
        self.app = app
        self.setup = setup
        self.grid_columnconfigure((0, 2), weight=1)
        self.grid_rowconfigure((0, 2), weight=1)

        panel = card(self)
        panel.grid(row=1, column=1, padx=24, pady=20)
        panel.grid_columnconfigure(1, minsize=365)
        panel.grid_rowconfigure(0, weight=1)

        identity = ctk.CTkFrame(panel, fg_color=NAVY, width=306, height=480, corner_radius=11)
        identity.grid(row=0, column=0, sticky="ns", padx=(1, 0), pady=1)
        identity.grid_propagate(False)
        identity.grid_rowconfigure(1, weight=1)
        identity.grid_rowconfigure(3, weight=1)
        brand(identity, size=20, wraplength=208).grid(row=0, column=0, sticky="w", padx=26, pady=(25, 0))

        overview = ctk.CTkFrame(identity, fg_color="transparent")
        overview.grid(row=2, column=0, sticky="ew", padx=26)
        text(overview, "Patient\nManagement", size=33, color=WHITE, weight="bold",
             justify="left").grid(row=0, column=0, sticky="w")
        text(overview, "Register, find and manage patient records in one place.",
             size=14, color="#C5D6E2", justify="left", wraplength=228).grid(
            row=1, column=0, sticky="w", pady=(12, 0)
        )
        footer = ctk.CTkFrame(identity, fg_color=NAVY_DARK, corner_radius=7)
        footer.grid(row=4, column=0, sticky="ew", padx=26, pady=(0, 25))
        text(footer, "Offline desktop workspace", size=12, color="#BFE4E0").grid(
            row=0, column=0, padx=12, pady=4, sticky="w"
        )

        form = ctk.CTkFrame(panel, fg_color=WHITE)
        form.grid(row=0, column=1, sticky="ew", padx=31, pady=19)
        form.grid_columnconfigure(0, weight=1)
        title = f"{'Set up' if setup else 'Sign in to'} {APP_NAME}"
        description = ("Create the first administrator account."
                       if setup else "Use your staff account to continue.")
        text(form, title, size=25, weight="bold", wraplength=300, justify="left").grid(
            row=0, column=0, sticky="w"
        )
        text(form, description, color=GRAY).grid(row=1, column=0, sticky="w", pady=(0, 11))
        next_row = 2
        self.full_name = None
        self.confirmation = None
        if setup:
            self.full_name = self._field(form, next_row, "Full name", placeholder_text="e.g. Dawit Bekele")
            next_row += 2
        self.username = self._field(form, next_row, "Username", placeholder_text="Enter username")
        self.password = self._field(form, next_row + 2, "Password", show="*",
                                    placeholder_text="At least 12 characters" if setup else "Enter password")
        next_row += 4
        if setup:
            self.confirmation = self._field(form, next_row, "Confirm password", show="*",
                                            placeholder_text="Re-enter password")
            next_row += 2

        self.show_password = ctk.CTkCheckBox(
            form, text="Show password", command=self._toggle_password, height=22,
            checkbox_width=17, checkbox_height=17, border_width=1,
            fg_color=TEAL_DARK, hover_color=TEAL_DARK, text_color=NAVY, font=font(12),
        )
        self.show_password.grid(row=next_row, column=0, sticky="w", pady=(10, 13))
        self.submit = button(form, "Create administrator" if setup else "Sign in",
                             self._submit, height=39)
        self.submit.grid(row=next_row + 1, column=0, sticky="ew")
        (self.full_name or self.username).focus_set()

    def _field(self, parent, row, label, **options):
        text(parent, label, size=12, weight="bold").grid(row=row, column=0, sticky="w")
        field = entry(parent, **options)
        field.grid(row=row + 1, column=0, sticky="ew", pady=(1, 5))
        field.bind("<Return>", self._submit)
        return field

    def _toggle_password(self):
        mask = "" if self.show_password.get() else "*"
        self.password.configure(show=mask)
        if self.confirmation is not None:
            self.confirmation.configure(show=mask)

    def _submit(self, _event=None):
        username, password = self.username.get(), self.password.get()
        if self.setup:
            self.app.create_admin(self.full_name.get(), username, password, self.confirmation.get())
        else:
            self.app.sign_in(username, password)
        return "break"
