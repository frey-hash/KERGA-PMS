"""First enrollment, sign-in and locked-session screens."""

import customtkinter as ctk

from auth_artwork import backdrop
from config import ASSETS, SLOGAN
from ui import (
    ACCENT,
    CARD,
    INK,
    LINE,
    MUTED,
    RED,
    TEAL,
    art,
    button,
    dark,
    entry,
    font,
    frame,
    icon,
    label,
    loaded_image,
)


def identity(parent, large=False):
    brand = frame(parent)
    w = 131 if large else 91
    mark = ctk.CTkImage(loaded_image(ASSETS / "logo-light.png"), size=(w, int(w * 0.86)))
    mark_box = frame(brand, "white" if dark() else "transparent", radius=16)
    mark_box.grid(row=0, column=0, rowspan=2, padx=(0, 10))
    label(mark_box, image=mark).grid(row=0, column=0, padx=5 if dark() else 0, pady=5 if dark() else 0)
    label(brand, "KERGA", 54 if large else 44, True, INK, height=60 if large else 48).grid(
        row=0, column=1, sticky="sw"
    )
    label(brand, "Patient Management System", 14 if large else 12, True, INK).grid(
        row=1, column=1, sticky="nw"
    )
    return brand


class Splash(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=("#EDF8FA", "#122D3D"), corner_radius=0)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        label(self, image=art("stethoscope", 150, 417)).place(relx=1, y=0, anchor="ne")
        content = frame(self)
        content.grid(row=0, column=0)
        identity(content, True).grid(row=0, column=0)
        label(content, SLOGAN, 17, True, ACCENT).grid(row=1, column=0, pady=(18, 32))
        self.progress = ctk.CTkProgressBar(content, progress_color=TEAL, fg_color=LINE, height=12, width=380)
        self.progress.grid(row=2, column=0)
        self.status = label(content, "Initializing KERGA…", 14, fg=INK)
        self.status.grid(row=3, column=0, pady=(13, 0))
        self.wave = ctk.CTkImage(loaded_image(ASSETS / "splash-wave.png"), size=(1180, 100))
        label(self, image=self.wave).place(relx=0.5, rely=1, anchor="s")
        self.bind(
            "<Configure>",
            lambda e: self.wave.configure(
                size=(
                    round(e.width / self._get_widget_scaling()) + 1,
                    round(e.height / self._get_widget_scaling() * 0.145),
                )
            ),
        )
        self.progress.set(0.08)

    def stage(self, caption, value):
        self.status.configure(text=caption)
        self.progress.set(value)


class LoginPage(ctk.CTkFrame):
    def __init__(self, parent, app, *, setup=False, locked=None):
        super().__init__(parent, fg_color=CARD, corner_radius=0)
        self.app, self.setup, self.locked = app, setup, locked
        self.background = label(self, "", anchor="center")
        self.background.place(relwidth=1, relheight=1)
        self.redraw_job = None
        self.rendered_size = None
        self.bind("<Configure>", self.request_art)
        self.form = form = frame(self)
        self.anchor_y = 0.467 if setup else 0.455
        form.place(relx=0.695, rely=self.anchor_y, anchor="center")
        if setup:
            form.bind("<Configure>", self.request_art)
        form.grid_columnconfigure(0, weight=1)
        frame(form, width=442, height=1).grid(row=10, column=0)
        identity(form).grid(row=0, column=0, pady=(0, 12 if setup else 23))
        title = "Administrator Setup" if setup else "Session Locked" if locked else "Sign In to Your Account"
        if app.database.is_demo:
            title = "Demo  ·  " + title
        label(
            form,
            "  " + title,
            20,
            True,
            INK,
            image=icon("shield-check" if setup else "lock-keyhole", "accent", 24),
            compound="left",
        ).grid(row=1, column=0, pady=(0, 9))
        self.full_name, self.confirmation = None, None
        if setup:
            self.full_name = self._field(form, 2, "Full name", "user-round")
        self.username = self._field(form, 3, "Username", "user-round")
        if locked or app.pref.get("username"):
            self.username.insert(0, locked or app.pref["username"])
            if locked:
                self.username.configure(state="disabled")
        self.password = self._field(form, 4, "Password", "lock-keyhole", True)
        if setup:
            self.confirmation = self._field(form, 5, "Confirm password", "shield-check", True)
            self.strength = label(form, "Use at least 12 characters", 12, fg=MUTED)
            self.strength.grid(row=6, column=0, sticky="w", pady=(0, 0))
            self.password.bind("<KeyRelease>", self.update_strength)
        elif not locked:
            self.remember = ctk.CTkCheckBox(
                form,
                text="Remember username",
                height=22,
                checkbox_width=17,
                checkbox_height=17,
                border_width=1,
                fg_color=TEAL,
                hover_color=TEAL,
                border_color=MUTED,
                text_color=INK,
                font=font(13),
            )
            self.remember.grid(row=6, column=0, sticky="w", pady=(8, 0))
            if app.pref.get("username"):
                self.remember.select()
        self.error = label(form, "", 12, True, RED, wraplength=417, justify="left")
        self.error.grid(row=7, column=0, sticky="w", pady=(1, 5))
        self.submit = button(
            form,
            "Create Administrator Account" if setup else "Unlock" if locked else "Sign In",
            self._submit,
            "arrow-right",
            height=46,
            size=15,
        )
        self.submit.configure(corner_radius=22)
        self.submit.grid(row=8, column=0, sticky="ew")
        self.submit._canvas.configure(takefocus=True)
        self.submit.bind("<Return>", self._submit)
        self.submit.bind("<space>", self._submit)
        self.submit.bind("<FocusIn>", lambda e: self.submit.configure(border_width=2, border_color=INK))
        self.submit.bind("<FocusOut>", lambda e: self.submit.configure(border_width=0))
        if locked:
            button(form, "Log out / switch account", app.logout, kind="quiet").grid(row=9, column=0, pady=5)
        else:
            label(form, SLOGAN, 12, fg=ACCENT).grid(row=9, column=0, pady=(9, 0))
        initial = self.full_name or (self.password if self.username.get() else self.username)
        self.app.after(80, lambda: initial.focus_set() if initial.winfo_exists() else None)

    def request_art(self, event):
        # Dragging a window should not retain a full-screen bitmap for every size.
        if self.redraw_job is not None:
            self.after_cancel(self.redraw_job)
        self.redraw_job = (
            self.after(55, self.draw_art) if self.rendered_size else self.after_idle(self.draw_art)
        )

    def draw_art(self):
        self.redraw_job = None
        width, height = self.winfo_width(), self.winfo_height()
        clearance = (
            round(height * (1 - self.anchor_y) - self.form.winfo_reqheight() / 2) if self.setup else None
        )
        key = (width, height, dark(), clearance)
        if width < 100 or height < 100 or key == self.rendered_size:
            return
        self.rendered_size = key
        scale = self._get_widget_scaling()
        picture = backdrop(width, height, dark(), clearance)
        self.scene = ctk.CTkImage(picture, size=(width / scale, height / scale))
        self.background.configure(image=self.scene)
        portion = min(0.405, 0.82 * height / width)
        self.form.place_configure(relx=0.49 + portion / 2)

    def destroy(self):
        if self.redraw_job is not None:
            self.after_cancel(self.redraw_job)
        super().destroy()

    def _field(self, parent, row, name, ico, secret=False):
        group = frame(parent)
        group.grid(row=row, column=0, sticky="ew", pady=(4, 4))
        group.grid_columnconfigure(0, weight=1)
        label(group, name, 12, True, INK, height=18).grid(row=0, column=0, sticky="w", pady=(0, 3))
        box = frame(group, CARD, 10, 1)
        box.grid(row=1, column=0, sticky="ew")
        box.grid_columnconfigure(1, weight=1)
        label(box, image=icon(ico, "adaptive", 19)).grid(row=0, column=0, padx=(15, 5))
        field = entry(box, "", height=36 if self.setup else 42, show="•" if secret else "")
        field.configure(border_width=0)
        field.grid(row=0, column=1, sticky="ew", pady=3, padx=(0, 5))
        field.bind("<Return>", self._submit)
        field.bind("<FocusIn>", lambda e: box.configure(border_color=TEAL))
        field.bind("<FocusOut>", lambda e: box.configure(border_color=LINE))
        if secret:

            def toggle():
                visible = field.cget("show") == ""
                field.configure(show="•" if visible else "")
                eye.configure(image=icon("eye" if visible else "eye-off"))

            eye = button(box, "", toggle, "eye", "quiet", height=32)
            eye.grid(row=0, column=2, padx=(0, 7))
            eye._canvas.configure(takefocus=True)
            eye.bind("<space>", lambda e: toggle())
            eye.bind("<FocusIn>", lambda e: eye.configure(border_width=2, border_color=TEAL))
            eye.bind("<FocusOut>", lambda e: eye.configure(border_width=0))
        return field

    def update_strength(self, *_):
        password = self.password.get()
        if len(password) < 12:
            self.strength.configure(text=f"{len(password)} / 12 characters minimum", text_color=MUTED)
        else:
            strong = len(password) >= 16 and len(set(password)) >= 9
            self.strength.configure(
                text="Strong length and variety"
                if strong
                else "Minimum met · A longer passphrase is stronger",
                text_color=ACCENT,
            )

    def _submit(self, _event=None):
        username, password = self.username.get(), self.password.get()
        if self.setup:
            self.app.create_admin(self.full_name.get(), username, password, self.confirmation.get())
        else:
            self.app.sign_in(username, password)
        return "break"
