"""Launch KERGA and manage one native window and active staff session."""

import argparse
import json
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from time import monotonic
from tkinter import TclError, messagebox

import customtkinter as ctk

from auth import AccessDenied, AuthenticationError, AuthService
from clinic import Clinic
from config import APP_NAME, ASSETS, DATABASE_PATH, NAV, ROLE_LABELS, TITLE
from dashboard import DashboardPage
from database import Database, SessionExpired
from login import LoginPage, Splash
from operations import PatientService
from records import Records
from registration import PatientForm
from reporting import ReportService
from reports import ReportsPage
from settings import Settings
from ui import (
    ACCENT,
    BG,
    CARD,
    INK,
    MUTED,
    TEAL,
    Success,
    art,
    button,
    frame,
    icon,
    label,
    pixels,
    set_text_size,
    style_tree,
)
from validation import ValidationError

DESCRIPTIONS = dict(
    dashboard="Overview of patient records and activity",
    patients="Search and update patient information",
    register="Enter details for a new patient",
    doctors="Manage doctors and availability",
    appointments="Manage bookings and visit status",
    medical="Review visits and treatment notes",
    bills="Track charges and payments in ETB",
    reports="Activity and trends by date",
    staff="Manage staff access and reset passwords",
    logs="Staff actions and duplicate overrides",
    settings="Workspace preferences and local data",
)
SIDEBAR = "#073F54"


class Application(ctk.CTk):
    """Own the current session and switch CTkFrame pages inside one window."""

    def __init__(self, database_path=None, *, splash=True):
        self.standard_path = database_path or DATABASE_PATH
        self.pref_file = Path(database_path or DATABASE_PATH).parent / "kerga.local"
        try:
            self.pref = json.loads(self.pref_file.read_text(encoding="utf-8"))
            if not isinstance(self.pref, dict):
                self.pref = {}
        except (OSError, ValueError):
            self.pref = {}
        self.pref["text_size"] = set_text_size(self.pref.get("text_size"))
        if self.pref.get("theme") not in ("Light", "Dark", "System"):
            self.pref["theme"] = "Light"
        ctk.set_appearance_mode(self.pref["theme"])
        super().__init__(fg_color=BG)
        art.cache_clear()
        icon.cache_clear()
        self.title(TITLE)
        # Keep the native controls reachable on smaller or high-DPI displays.
        scale = self._get_window_scaling()
        ratio = min(
            1, self.winfo_screenwidth() / (1030 * scale), (self.winfo_screenheight() - 68) / (625 * scale)
        )
        if ratio < 1:
            ctk.set_widget_scaling(ctk.ScalingTracker.widget_scaling * ratio)
            ctk.set_window_scaling(ctk.ScalingTracker.window_scaling * ratio)
            # Applying scaling temporarily locks CTk to its original default size.
            # Restore the bounds immediately so the first form fits on first paint.
            self.maxsize(10000, 10000)
            self.minsize(1020, 625)
        screen_scale = self._get_window_scaling()
        width = min(1280, int((self.winfo_screenwidth() - 10) / screen_scale))
        height = min(730, int((self.winfo_screenheight() - 68) / screen_scale))
        self.geometry(f"{width}x{height}")
        self.minsize(1020, 625)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.user = self.screen = self.page = self.clinic = self.destination = None
        self.success_dialog = None
        self.locked_key = None
        self.last_activity = monotonic()
        self.idle_seconds = 300
        for event in ("<KeyPress>", "<ButtonPress>", "<MouseWheel>", "<Motion>"):
            self.bind_all(event, self.activity, add="+")
        self.collapsed = False
        self.banner = None
        self.failures = []
        self.protocol("WM_DELETE_WINDOW", self.shutdown)
        self.bind("<Control-l>", lambda _: self.lock() if self.user else None)
        if sys.platform == "win32":
            self.after(220, lambda: self.iconbitmap(str(ASSETS / "KERGA.ico")))
        else:
            from PIL import Image, ImageTk

            self.iconphoto(True, ImageTk.PhotoImage(Image.open(ASSETS / "logo-transparent.png")))
        style_tree(self)
        if splash:
            self.screen = Splash(self)
            self.screen.grid(row=0, column=0, sticky="nsew")
            self.after(35, lambda: self.start(database_path))
        else:
            self.ready(Database(database_path))
        self.after(1000, self.tick)
        self.after(12000, self.verify_session)

    def start(self, path):
        self.screen.stage("Checking database…", 0.32)
        pool = ThreadPoolExecutor(max_workers=1)

        def load():
            db = Database(path)
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: F401

            return db

        task = pool.submit(load)
        pool.shutdown(wait=False)

        def poll():
            if task.done():
                if task.exception():
                    messagebox.showerror("KERGA startup", str(task.exception()), parent=self)
                    self.destroy()
                    return
                self.screen.stage("Loading interface…", 1)
                self.after(50, lambda: self.ready(task.result()))
            else:
                self.screen.progress.set(min(0.88, self.screen.progress.get() + 0.035))
                self.after(40, poll)

        self.after(50, poll)

    def ready(self, database):
        self.database = database
        self.pref_file = database.path.parent / "kerga.local"
        self.auth = AuthService(database)
        self.patients = PatientService(database, self.auth)
        self.reports = ReportService(self.patients)
        self.show_login()

    def switch_workspace(self):
        """Switch only after the current admin has confirmed in Settings."""
        from config import demo_path

        with self.clinic.access("settings", admin_only=True):
            pass
        target = (
            Database(
                self.standard_path
                if Path(self.standard_path).resolve() != self.database.path
                else DATABASE_PATH
            )
            if self.database.is_demo
            else Database(demo_path(), demo=True)
        )
        self.logout()
        self.ready(target)

    def show_login(self, locked=None):
        if self.screen is not None:
            self.screen.destroy()
        self.page = None
        setup = False if locked else self.auth.needs_setup()
        self.title(TITLE + "  •  " + ("Administrator setup" if setup else "Locked" if locked else "Login"))
        self.screen = LoginPage(self, self, setup=setup, locked=locked)
        self.screen.grid(row=0, column=0, sticky="nsew")

    def create_admin(self, full_name, username, password, confirmation):
        try:
            self.auth.setup_admin(full_name, username, password, confirmation)
        except ValidationError as error:
            self.screen.error.configure(text=str(error))
            return
        except AccessDenied:
            self.show_login()
            return
        self.show_login()
        self.screen.username.delete(0, "end")
        self.screen.username.insert(0, username)
        self.screen.error.configure(text="Administrator created. Sign in to continue.", text_color=ACCENT)
        self.screen.password.focus_set()

    def sign_in(self, username, password):
        try:
            if self.screen.locked:
                if not self.auth.still_active(self.locked_key):
                    self.invalidate()
                    return
                username = self.screen.locked
            self.user = self.auth.login(username, password)
        except (AuthenticationError, ValidationError) as error:
            self.screen.error.configure(text=str(error), text_color=("#B73549", "#FF8994"))
            return
        if self.screen.locked and self.auth.session_key() != self.locked_key:
            self.invalidate()
            return
        self.locked_key = None
        if not self.screen.locked:
            self.pref["username"] = self.user.username if self.screen.remember.get() else ""
            self.save_preferences()
        self.clinic = Clinic(self.database, self.auth)
        self.idle_seconds = self.clinic.timeout() * 60
        self.last_activity = monotonic()
        self._build_workspace()
        self.navigate("dashboard")

    def shutdown(self):
        if self.user:
            try:
                self.clinic.logout()
            except sqlite3.Error:
                self.auth.logout()
        self.destroy()

    def activity(self, event):
        if self.user:
            self.last_activity = monotonic()

    def lock(self):
        if self.user:
            self.locked_key = self.auth.session_key()
            self.logout(self.user.username, "Session locked")

    def invalidate(self):
        self.logout(action="Session invalidated")
        self.screen.error.configure(text="Account access changed. Please sign in again.")

    def logout(self, locked=None, action="Signed out"):
        # Destroy secondary windows before replacing the workspace. This also
        # ends nested wait_window calls without accepting their confirmations.
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkToplevel):
                child.destroy()
        self.success_dialog = None
        clinic = self.clinic
        key = self.locked_key
        self.user = self.clinic = self.destination = None
        self.navigation = {}
        if not locked:
            self.locked_key = None
        self.auth.logout()
        self.show_login(locked)
        try:
            if clinic:
                clinic.logout(action)
            elif key:
                from database import log

                with self.database.transaction(True) as db:
                    log(db, key[0], action)
        except sqlite3.Error:
            pass

    def success(self, title, message="", patient=None):
        if self.user:
            self.success_dialog = Success(self, title, message, patient)
            return self.success_dialog

    def save_preferences(self):
        try:
            self.pref_file.write_text(
                json.dumps({k: self.pref.get(k, "") for k in ("theme", "username", "text_size")}),
                encoding="utf-8",
            )
        except OSError:
            self.notify("Could not save preferences")

    def resize_text(self, value):
        if value == self.pref["text_size"]:
            return
        self.pref["text_size"] = set_text_size(value)
        self.save_preferences()
        self.after_idle(self.rebuild_settings)

    def rebuild_settings(self):
        if self.user and self.destination == "settings":
            style_tree(self)
            self._build_workspace()
            self.navigate("settings")

    def theme(self, value):
        self.pref["theme"] = value
        self.save_preferences()
        ctk.set_appearance_mode(value)
        style_tree(self)
        self.after_idle(lambda: self.navigate(self.destination) if self.user else None)

    def _build_workspace(self):
        self.screen.destroy()
        self.screen = frame(self, BG)
        self.screen.grid(row=0, column=0, sticky="nsew")
        self.screen.grid_columnconfigure(1, weight=1)
        self.screen.grid_rowconfigure(1, weight=1)
        self.build_sidebar()
        header = frame(self.screen)
        header.grid(row=0, column=1, sticky="ew", padx=22, pady=(19, 18))
        header.grid_columnconfigure(0, weight=1)
        self.heading = label(header, "", 27, True, INK, height=34)
        self.heading.grid(row=0, column=0, sticky="w")
        self.description = label(header, "", 12, fg=MUTED, justify="left")
        self.description.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        self.description.bind("<Configure>", self.wrap_description)
        clock = frame(header, CARD, 18, 1)
        clock.grid(row=0, column=1, rowspan=2, padx=(4, 12))
        self.date_label = label(
            clock, "", 12, True, INK, image=icon("calendar-days", "accent"), compound="left"
        )
        self.date_label.grid(row=0, column=0, padx=13, pady=9)
        profile = frame(header, CARD, 22, 1)
        profile.grid(row=0, column=2, rowspan=2)
        label(
            profile,
            "",
            image=icon("user-round", "white", 21),
            width=35,
            height=35,
            anchor="center",
            corner_radius=18,
            fg_color=TEAL,
        ).grid(row=0, column=0, rowspan=2, padx=9)
        self.name_label = label(profile, "", 13, True, INK, height=17)
        self.name_label.grid(row=0, column=1, pady=(7, 0), sticky="w")
        label(profile, ROLE_LABELS[self.user.role], 11, fg=MUTED, height=16).grid(
            row=1, column=1, pady=(0, 7), sticky="w"
        )
        button(profile, "", self.lock, "lock-keyhole", "quiet", height=31, width=29).grid(
            row=0, column=2, rowspan=2, padx=(4, 9)
        )
        self.content = frame(self.screen)
        self.content.grid(row=1, column=1, sticky="nsew", padx=21)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        footer = frame(self.screen, height=42)
        footer.grid(row=2, column=1, sticky="ew")
        label(footer, image=art("footer", 810, 44)).place(relx=1, rely=1, anchor="se")
        if self.database.is_demo:
            label(footer, "  DEMO   /   Fictional Ethiopian records  ", 11, True, ACCENT, fg_color=BG).place(
                x=18, rely=0.5, anchor="w"
            )

    def build_sidebar(self):
        slim = self.collapsed
        w = 78 if slim else (260 if pixels() > 16 else 242)
        self.sidebar = side = frame(self.screen, SIDEBAR, width=w)
        side.grid(row=0, column=0, rowspan=3, sticky="ns")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(1, weight=1)
        brand = frame(side)
        brand.grid(row=0, column=0, pady=(12, 9))
        label(brand, image=art("logo-sidebar", 49, 45)).grid(row=0, column=0, rowspan=2, padx=(0, 6))
        if not slim:
            label(brand, "KERGA PMS", 19, True, "white", height=23).grid(row=0, column=1, sticky="sw")
            label(brand, "Patient Management System", 9, fg="#D4F0EE", height=15).grid(
                row=1, column=1, sticky="nw"
            )
        menu = ctk.CTkScrollableFrame(
            side,
            width=w - 20,
            fg_color=SIDEBAR,
            corner_radius=0,
            scrollbar_button_color="#296980",
            scrollbar_button_hover_color="#327487",
        )
        menu.grid(row=1, column=0, sticky="nsew", padx=(8, 0))
        menu.grid_columnconfigure(0, weight=1)
        self.navigation = {}
        for i, (k, (name, ico)) in enumerate(NAV.items()):
            if not self.clinic.allowed(k):
                continue
            if k in ("reports", "settings"):
                frame(menu, "#326172", height=1).grid(row=i * 2, column=0, sticky="ew", padx=10, pady=3)

            def go(key=k):
                self.navigate(key)

            b = button(
                menu,
                "" if slim else "  " + name,
                go,
                ico,
                "nav",
                anchor="center" if slim else "w",
                width=45 if slim else 192,
                height=34,
                pixels=18,
                bold=False,
                border_spacing=5,
            )
            b.grid(row=i * 2 + 1, column=0, sticky="ew", pady=1)
            self.navigation[k] = b
        tools = frame(side)
        tools.grid(row=2, column=0, padx=9, pady=(2, 7), sticky="ew")
        tools.grid_columnconfigure(0, weight=1)
        button(
            tools,
            "" if slim else "  Logout",
            self.logout,
            "log-out",
            "nav",
            anchor="center" if slim else "w",
            width=41,
            height=35,
            bold=False,
            border_spacing=8,
        ).grid(row=0, column=0, sticky="ew")
        button(tools, "", self.collapse, "panel-left", "nav", width=33, height=33).grid(
            row=int(slim), column=int(not slim)
        )
        if not slim:
            label(side, image=art("landscape", w, 74)).grid(row=3, column=0, sticky="s")

    def collapse(self):
        self.collapsed = not self.collapsed
        self.sidebar.destroy()
        self.build_sidebar()
        self.highlight()

    def highlight(self):
        for k, b in self.navigation.items():
            selected = k == self.destination
            b.configure(
                fg_color="#0C8A84" if selected else "transparent",
                hover_color="#0A817B" if selected else "#15536A",
                image=icon(NAV[k][1], "white" if selected else "nav", 18),
            )

    def refresh_identity(self):
        self.user = self.auth.current_user()
        name = self.user.full_name
        self.name_label.configure(text=name if len(name) < 16 else name[:13] + "…")
        self.clock()

    def clock(self):
        width = self.winfo_width() / self._get_window_scaling()
        compact = width < 1270 or pixels() > 16
        mask = "  %d %b %Y  %H:%M" if compact else "   %a, %b %d, %Y   %I:%M %p"
        if width < 1110 and pixels() > 16:
            mask = "  %d %b   %H:%M"
        self.date_label.configure(text=datetime.now().strftime(mask))

    def wrap_description(self, _event):
        available = max(120, int(self.description.winfo_width() / self._get_window_scaling()) - 3)
        if self.description.cget("wraplength") != available:
            self.description.configure(wraplength=available)

    def verify_session(self):
        try:
            if self.user:
                self.auth.current_user()
                self.idle_seconds = self.clinic.timeout() * 60
            elif self.locked_key and not self.auth.still_active(self.locked_key):
                self.invalidate()
        except (AccessDenied, SessionExpired):
            self.invalidate()
        except sqlite3.Error:
            pass
        finally:
            self.after(12000, self.verify_session)

    def tick(self):
        self.after(1000, self.tick)
        if self.user:
            if monotonic() - self.last_activity >= self.idle_seconds:
                self.lock()
            else:
                self.clock()

    def navigate(self, destination):
        if not self.user:
            return
        self.refresh_identity()
        if destination not in self.navigation:
            raise AccessDenied("This page is unavailable for your role.")
        if self.page is not None:
            self.page.destroy()
        self.destination = destination
        self.title(APP_NAME + ("  •  DEMO" if self.database.is_demo else "") + "  •  " + NAV[destination][0])
        self.heading.configure(text=NAV[destination][0])
        self.description.configure(text=DESCRIPTIONS[destination])
        self.highlight()
        pages = {
            "dashboard": DashboardPage,
            "register": PatientForm,
            "reports": ReportsPage,
            "settings": Settings,
        }
        if destination in pages:
            self.page = pages[destination](self.content, self)
        else:
            self.page = Records(self.content, self, destination)
        self.page.grid(row=0, column=0, sticky="nsew")

    def refresh(self):
        self.refresh_identity()
        if hasattr(self.page, "refresh"):
            self.page.refresh()

    def notify(self, message):
        if self.banner and self.banner.winfo_exists():
            self.banner.destroy()
        self.banner = label(
            self.screen,
            "   " + message + "   ",
            13,
            True,
            "white",
            fg_color="#08796D",
            height=38,
            corner_radius=10,
        )
        self.banner.place(relx=0.98, y=22, anchor="ne")
        banner = self.banner
        self.after(3600, lambda: banner.destroy() if banner.winfo_exists() else None)

    def report_callback_exception(self, kind, error, tb):
        if isinstance(error, (AccessDenied, SessionExpired)):
            if isinstance(error, SessionExpired) or self.auth._user_id is None:
                self.invalidate()
                return
            messagebox.showerror("KERGA — Access denied", str(error), parent=self)
        elif isinstance(error, (sqlite3.Error, OSError)):
            messagebox.showerror("KERGA — Storage error", str(error), parent=self.grab_current() or self)
        elif isinstance(error, ValidationError):
            messagebox.showwarning(
                "KERGA — Check the information", str(error), parent=self.grab_current() or self
            )
        else:
            self.failures.append(str(error))
            super().report_callback_exception(kind, error, tb)


def main():
    parser = argparse.ArgumentParser(description=f"Launch {APP_NAME}.")
    parser.add_argument("--database", type=Path, default=None, help="open a separate SQLite database")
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
