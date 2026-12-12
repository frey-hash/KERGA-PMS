"""Launch CarePoint and manage the single desktop window and session."""

import argparse
import sqlite3
import sys
from datetime import date
from pathlib import Path
from tkinter import TclError, messagebox

import customtkinter as ctk

from auth import AccessDenied, AuthenticationError, AuthService
from config import ADMIN, APP_NAME, BACKGROUND, DATABASE_PATH, GRAY, NAVY, NAVY_DARK, ROLE_LABELS, WHITE
from dashboard import DashboardPage
from database import Database
from login import LoginPage
from operations import PatientService
from patient_page import PatientPage
from reporting import ReportService
from reports import ReportsPage
from ui import brand, button, configure_tables, text
from users import UsersPage
from validation import ValidationError


class Application(ctk.CTk):
    """Own the current session and switch CTkFrame pages inside one window."""

    def __init__(self, database_path=DATABASE_PATH):
        self.database = Database(database_path)
        self.database.initialize()
        ctk.set_appearance_mode("light")
        super().__init__(fg_color=BACKGROUND)
        self.title(APP_NAME)
        self.geometry("1140x680")
        self.minsize(1020, 625)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        configure_tables(self)

        self.auth = AuthService(self.database)
        self.patients = PatientService(self.database, self.auth)
        self.reports = ReportService(self.patients)
        self.user = None
        self.screen = None
        self.page = None
        self.show_login()

    def show_login(self):
        setup = self.auth.needs_setup()
        if self.screen is not None:
            self.screen.destroy()
        self.page = None
        self.screen = LoginPage(self, self, setup=setup)
        self.screen.grid(row=0, column=0, sticky="nsew")

    def create_admin(self, full_name, username, password, confirmation):
        success, _ = self.perform(self.auth.setup_admin, full_name, username, password, confirmation)
        if success:
            self.show_login()
            messagebox.showinfo("Setup complete", "The administrator account is ready. Sign in to continue.",
                                parent=self)
        elif not self.auth.needs_setup():
            self.show_login()

    def sign_in(self, username, password):
        success, user = self.perform(self.auth.login, username, password)
        if success:
            self.user = user
            self._build_workspace()
            self.navigate("Dashboard")

    def logout(self):
        self.auth.logout()
        self.user = None
        self.show_login()

    def _build_workspace(self):
        self.screen.destroy()
        self.screen = ctk.CTkFrame(self, fg_color=BACKGROUND, corner_radius=0)
        self.screen.grid(row=0, column=0, sticky="nsew")
        self.screen.grid_columnconfigure(1, weight=1)
        self.screen.grid_rowconfigure(1, weight=1)

        sidebar = ctk.CTkFrame(self.screen, width=176, fg_color=NAVY, corner_radius=0)
        sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(7, weight=1)
        brand(sidebar, size=15).grid(row=0, column=0, sticky="w", padx=12, pady=(15, 21))

        self.navigation = {}
        destinations = ["Dashboard", "Manage Patients", "Reports"]
        if self.user.role == ADMIN:
            destinations.append("User Accounts")
        for index, name in enumerate(destinations, start=1):
            control = button(sidebar, name, lambda destination=name: self.navigate(destination),
                             color=NAVY, hover="#1D465D", text_color="#DCE9F0", width=130,
                             height=38, anchor="w")
            control.grid(row=index, column=0, sticky="ew", padx=10, pady=2)
            self.navigation[name] = control
        button(sidebar, "Log out", self.logout, color=NAVY_DARK, hover="#1D465D",
               height=36, anchor="w").grid(row=8, column=0, sticky="ew", padx=10, pady=(4, 14))

        header = ctk.CTkFrame(self.screen, fg_color=WHITE, corner_radius=0, height=56)
        header.grid(row=0, column=1, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)
        header.grid_rowconfigure(0, weight=1)
        self.date_label = text(header, "", color=GRAY, size=12)
        self.date_label.grid(row=0, column=0, sticky="w", padx=19)
        self.name_label = text(header, "", weight="bold", size=13)
        self.name_label.grid(row=0, column=1, sticky="e", padx=(0, 10))
        role_chip = ctk.CTkFrame(header, fg_color="#E6F4F1", corner_radius=6)
        role_chip.grid(row=0, column=2, sticky="e", padx=(0, 19))
        text(role_chip, ROLE_LABELS[self.user.role], color="#09685F", size=11, weight="bold").grid(
            row=0, column=0, padx=8, pady=1
        )

        self.content = ctk.CTkFrame(self.screen, fg_color=BACKGROUND, corner_radius=0)
        self.content.grid(row=1, column=1, sticky="nsew", padx=19, pady=(12, 15))
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

    def refresh_identity(self):
        success, user = self.perform(self.auth.current_user)
        if success and self.user is not None:
            self.user = user
            self.name_label.configure(text=user.full_name)
            self.date_label.configure(text=date.today().strftime("%A, %d %B %Y"))
        return success

    def navigate(self, destination):
        if self.user is None or not self.refresh_identity():
            return
        if destination not in self.navigation or (destination == "User Accounts" and self.user.role != ADMIN):
            messagebox.showerror("Access denied", "This page is unavailable for your role.", parent=self)
            return
        if self.page is not None:
            self.page.destroy()
        for name, control in self.navigation.items():
            control.configure(fg_color="#21566A" if name == destination else NAVY,
                              text_color=WHITE if name == destination else "#DCE9F0")
        if destination == "Dashboard":
            self.page = DashboardPage(self.content, self)
        elif destination == "Manage Patients":
            self.page = PatientPage(self.content, self, self.user)
        elif destination == "Reports":
            self.page = ReportsPage(self.content, self, self.user)
        else:
            self.page = UsersPage(self.content, self)
        self.page.grid(row=0, column=0, sticky="nsew")

    def perform(self, action, *args, **kwargs):
        """Run a service action and translate expected errors into desktop dialogs."""
        try:
            return True, action(*args, **kwargs)
        except AuthenticationError as error:
            messagebox.showerror("Sign-in failed", str(error), parent=self)
        except ValidationError as error:
            messagebox.showwarning("Check the information", str(error), parent=self)
        except AccessDenied as error:
            messagebox.showerror("Access denied", str(error), parent=self)
            if self.user is not None:
                try:
                    self.auth.current_user()
                except AccessDenied:
                    self.after_idle(self.logout)
                except sqlite3.Error:
                    # A temporary database failure must not hide the original access message.
                    pass
        except sqlite3.Error:
            messagebox.showerror("Database error", f"{APP_NAME} could not complete the database operation. "
                                 "Close other database tools and try again.", parent=self)
        except OSError as error:
            messagebox.showerror("File error", f"{APP_NAME} could not complete the file operation.\n{error}", parent=self)
        return False, None


def main():
    parser = argparse.ArgumentParser(description=f"Launch {APP_NAME}.")
    parser.add_argument("--database", type=Path, default=DATABASE_PATH, help="open a separate SQLite database")
    arguments = parser.parse_args()
    try:
        app = Application(arguments.database)
    except (OSError, sqlite3.Error, TclError) as error:
        print(f"{APP_NAME} could not start: {error}", file=sys.stderr)
        return 1
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
