"""Shared KERGA widgets. All page layouts use grid."""

import calendar
import json
import sys
from datetime import date
from functools import lru_cache
from tkinter import ttk

import customtkinter as c
from PIL import Image

from config import ASSETS
from validation import Invalid, iso

NAVY = "#0B3D5C"
TEAL = "#0D9488"
GREEN = "#22C55E"
MINT = "#E6F4F1"
BG = ("#F2F7F8", "#0B1D29")
CARD = ("#FFFFFF", "#122D3D")
SOFT = (MINT, "#183F46")
INK = (NAVY, "#E9F6FA")
TEXT = ("#223F52", "#E0EAF0")
MUTED = ("#61788B", "#A7BFCB")
LINE = ("#D7E4E8", "#315061")
ACCENT = ("#087E75", "#67DECB")
RED = ("#B73549", "#FF8994")
BLUE = "#2868B6"
FACE = "Segoe UI" if sys.platform == "win32" else "Liberation Sans"


def loaded_image(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def dark():
    return c.get_appearance_mode() == "Dark"


def color(pair):
    return pair[int(dark())] if isinstance(pair, tuple) else pair


TEXT_SIZES = {"Compact": 14, "Standard": 16, "Large": 18}
_text_size = "Standard"


def set_text_size(value):
    global _text_size
    _text_size = value if isinstance(value, str) and value in TEXT_SIZES else "Standard"
    return _text_size


def pixels(size=13):
    """Logical sizes, before the operating system's DPI scale is applied."""
    increase = TEXT_SIZES[_text_size] - 13
    if size < 11:
        return size + min(increase, 2)
    return size + increase


def font(size=13, bold=False):
    return c.CTkFont(family=FACE, size=pixels(size), weight="bold" if bold else "normal")


@lru_cache(maxsize=240)
def art(name, w, h):
    if name == "logo-transparent":
        return c.CTkImage(
            loaded_image(ASSETS / "logo-light.png"), loaded_image(ASSETS / "logo-dark.png"), size=(w, h)
        )
    return c.CTkImage(loaded_image(ASSETS / f"{name}.png"), size=(w, h))


@lru_cache(maxsize=1)
def icon_sheet():
    """Read the shared image and its named crop rectangles once."""
    boxes = json.loads((ASSETS / "icons.json").read_text(encoding="utf-8"))
    return loaded_image(ASSETS / "icons.png"), boxes


@lru_cache(maxsize=300)
def icon(name, shade="adaptive", size=18):
    sheet, boxes = icon_sheet()
    first, second = {
        "adaptive": ("ink", "nav" if f"{name}-nav" in boxes else "white"),
        "accent": ("mint", "pale"),
    }.get(shade, (shade, shade))
    return c.CTkImage(
        sheet.crop(boxes[f"{name}-{first}"]),
        sheet.crop(boxes[f"{name}-{second}"]),
        size=(size, size),
    )


def frame(parent, bg="transparent", radius=0, border=0, **kw):
    return c.CTkFrame(parent, fg_color=bg, corner_radius=radius, border_width=border, border_color=LINE, **kw)


def label(parent, text="", size=13, bold=False, fg=TEXT, **kw):
    return c.CTkLabel(
        parent,
        text=text,
        font=font(size, bold),
        text_color=fg,
        anchor=kw.pop("anchor", "w"),
        height=kw.pop("height", 22),
        **kw,
    )


def button(parent, text, command, ico=None, kind="primary", **kw):
    base, hover, fg, tint = {
        "primary": ("#087F76", "#066D68", "white", "white"),
        "soft": (SOFT, ("#CDEDE7", "#255861"), ACCENT, "accent"),
        "quiet": ("transparent", SOFT, MUTED, "adaptive"),
        "outline": (CARD, SOFT, INK, "adaptive"),
        "blue": (BLUE, "#225596", "white", "white"),
        "danger": (("#FDECEE", "#462834"), ("#FAD6DC", "#61283A"), RED, "red"),
        "delete": ("#BD364A", "#9F2739", "white", "white"),
        "nav": ("transparent", "#154E6D", "#D9EAF0", "nav"),
        "selected": ("#0D887F", "#0D9488", "white", "white"),
    }[kind]
    widget = c.CTkButton(
        parent,
        text=text,
        command=command,
        font=font(kw.pop("size", 13 if kind in ("nav", "selected") else 12), kw.pop("bold", True)),
        image=icon(ico, "white" if ico == "panel-left" else tint, kw.pop("pixels", 17)) if ico else None,
        fg_color=base,
        hover_color=hover,
        text_color=fg,
        height=kw.pop("height", 37),
        width=kw.pop("width", 34 if not text else 80),
        border_color=LINE,
        border_width=int(kind == "outline"),
        corner_radius=8,
        **kw,
    )
    widget.configure(cursor="hand2")
    return widget


def entry(parent, placeholder="", **kw):
    return c.CTkEntry(
        parent,
        placeholder_text=placeholder,
        height=kw.pop("height", 40),
        fg_color=CARD,
        border_color=LINE,
        border_width=1,
        corner_radius=8,
        text_color=TEXT,
        placeholder_text_color=MUTED,
        font=font(13),
        **kw,
    )


def combo(parent, choices, default=None, command=None, width=150, editable=False):
    field = c.CTkComboBox(
        parent,
        values=list(choices),
        width=width,
        height=40,
        corner_radius=8,
        border_color=LINE,
        border_width=1,
        button_color=SOFT,
        button_hover_color=LINE,
        fg_color=CARD,
        text_color=TEXT,
        dropdown_fg_color=CARD,
        dropdown_text_color=TEXT,
        dropdown_hover_color=SOFT,
        font=font(),
        dropdown_font=font(),
        command=command,
        state="normal" if editable else "readonly",
    )
    field.set(default if default is not None else choices[0])
    return field


class Modal(c.CTkToplevel):
    def __init__(self, parent, title, w=660, h=500, bg=CARD):
        self.owner = parent.winfo_toplevel()
        self.prior = self.owner.grab_current()
        super().__init__(self.owner, fg_color=bg)
        self.withdraw()
        self.title("KERGA  •  " + title)
        self.transient(self.owner)
        self.grid_columnconfigure(0, weight=1)
        self.owner.update_idletasks()
        scale = self._get_window_scaling()
        w = min(w, int((self.winfo_screenwidth() - 32) / scale))
        h = min(h, int((self.winfo_screenheight() - 66) / scale))
        x = max(
            0,
            min(
                int(self.winfo_screenwidth() - w * scale),
                int(self.owner.winfo_rootx() + (self.owner.winfo_width() - w * scale) / 2),
            ),
        )
        y = max(
            20,
            min(
                int(self.winfo_screenheight() - h * scale - 42),
                int(self.owner.winfo_rooty() + (self.owner.winfo_height() - h * scale) / 2),
            ),
        )
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(w, h)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        self.after_idle(self.show)

    def show(self):
        # A subtle perimeter separates the dialog even on displays without shadows.
        for x, y, anchor in [(0, 0, "nw"), (1, 0, "ne")]:
            frame(self, LINE, width=1).place(relx=x, rely=y, relheight=1, anchor=anchor)
        frame(self, LINE, height=1).place(relx=0, rely=1, relwidth=1, anchor="sw")
        frame(self, TEAL, height=4).place(relx=0, rely=0, relwidth=1)
        if sys.platform == "win32":
            self.after(220, lambda: self.iconbitmap(str(ASSETS / "KERGA.ico")))
        self.deiconify()
        self.lift()
        self.grab_set()
        self.focus_set()
        self.after(75, self.focus_if_active)

    def focus_if_active(self):
        if self.grab_current() is self and self.focus_get() is None:
            self.focus_force()

    def close(self):
        previous = self.prior
        self.grab_release()
        self.destroy()
        if previous and previous.winfo_exists():
            previous.grab_set()
            previous.focus_set()


def confirm(parent, title, text, action="Continue", danger=False):
    win = Modal(parent, title, 510, 290)
    win.answer = False
    label(win, title, 19, True, RED if danger else ("#986009", "#FFC76D")).grid(
        row=0, column=0, padx=25, pady=(25, 8), sticky="w"
    )
    label(win, text, 14, fg=MUTED, wraplength=435, justify="left").grid(row=1, column=0, padx=25, sticky="nw")
    win.grid_rowconfigure(1, weight=1)
    controls = frame(win)
    controls.grid(row=2, column=0, padx=24, pady=22, sticky="e")

    def accept():
        win.answer = True
        win.close()

    button(controls, "Cancel", win.close, kind="outline").grid(row=0, column=0, padx=10)
    button(controls, action, accept, kind="delete" if danger else "primary", width=112).grid(row=0, column=1)
    win.wait_window()
    return win.answer


def calendar_picker(parent, target):
    try:
        current = iso(target.get())
    except Invalid:
        current = date.today()
    win = Modal(parent, "Choose date • Gregorian", 390, 421)
    controls = frame(win)
    controls.grid(row=0, column=0, pady=(19, 10))
    days = frame(win)
    days.grid(row=1, column=0)

    def select(day):
        target.delete(0, "end")
        target.insert(0, day.isoformat())
        win.close()
        target._entry.event_generate("<<Picked>>")

    def render(*_):
        for child in days.winfo_children():
            child.destroy()
        m = months.index(month.get()) + 1
        y = int(year.get())
        for i, weekday in enumerate("Mo Tu We Th Fr Sa Su".split()):
            label(days, weekday, 11, True, MUTED).grid(row=0, column=i, pady=5)
        for r, week in enumerate(calendar.monthcalendar(y, m), 1):
            for col, n in enumerate(week):
                if n:
                    day = date(y, m, n)
                    button(
                        days,
                        str(n),
                        lambda d=day: select(d),
                        width=40,
                        height=34,
                        kind="primary" if day == current else "soft" if day == date.today() else "quiet",
                    ).grid(row=r, column=col, padx=2, pady=2)

    def move(offset):
        index = int(year.get()) * 12 + months.index(month.get()) + offset
        y, m = divmod(index, 12)
        if str(y) in years:
            year.set(str(y))
            month.set(months[m])
            render()

    months = list(calendar.month_name)[1:]
    years = [str(y) for y in range(date.today().year + 10, date.today().year - 132, -1)]
    month = combo(controls, months, months[current.month - 1], render, 155)
    year = combo(controls, years, str(current.year), render, 95)
    button(controls, "", lambda: move(-1), "chevron-left", "quiet").grid(row=0, column=0)
    month.grid(row=0, column=1, padx=6)
    year.grid(row=0, column=2, padx=6)
    button(controls, "", lambda: move(1), "chevron-right", "quiet").grid(row=0, column=3)
    button(win, "Today", lambda: select(date.today()), "calendar-days", "soft", width=130).grid(
        row=2, column=0, pady=8
    )
    render()


def style_tree(root):
    scale = root._get_window_scaling()
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Treeview",
        background=color(CARD),
        fieldbackground=color(CARD),
        foreground=color(TEXT),
        rowheight=round((28 + pixels()) * scale),
        borderwidth=0,
        font=(FACE, -round(pixels() * scale)),
    )
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure(
        "Treeview.Heading",
        font=(FACE, -round(pixels(12) * scale), "bold"),
        background=color(BG),
        foreground=color(MUTED),
        relief="flat",
        padding=(round(9 * scale), round(11 * scale)),
    )
    style.layout(
        "Treeview.Heading",
        [
            ("Treeheading.cell", {"sticky": "nswe"}),
            ("Treeheading.padding", {"sticky": "nswe", "children": [("Treeheading.text", {"sticky": "we"})]}),
        ],
    )
    style.map(
        "Treeview",
        background=[("selected", "#126E74" if dark() else "#D2F1EB")],
        foreground=[("selected", "white" if dark() else NAVY)],
    )
    style.map("Treeview.Heading", background=[("active", color(SOFT))])
    style.configure("Treeview.Heading", borderwidth=0)


class Grid(c.CTkFrame):
    """Sortable Treeview with independent display and record IDs."""

    def __init__(self, parent, columns, open_row=None, height=6, single=False):
        super().__init__(parent, fg_color=CARD, corner_radius=0)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.columns = columns
        self.tree = t = ttk.Treeview(
            self,
            columns=[k for k, _, _ in columns],
            show="headings",
            selectmode="browse" if single else "extended",
            height=height,
        )
        self.direction = False
        self.sort_key = None
        for k, title, width in columns:
            t.heading(k, text=title, anchor="w", command=lambda k=k: self.sort(k))
            width = round(width * self._get_widget_scaling() * max(1, pixels() / 15))
            t.column(k, minwidth=width, width=width, anchor="w")
        t.grid(row=0, column=0, sticky="nsew")
        self.y = c.CTkScrollbar(self, command=t.yview, width=12)
        self.x = c.CTkScrollbar(self, command=t.xview, orientation="horizontal", height=12)
        self.y.grid(row=0, column=1, sticky="ns")
        self.x.grid(row=1, column=0, sticky="ew")

        def show(bar, first, last):
            bar.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                bar.grid_remove()
            else:
                bar.grid()

        t.configure(
            yscrollcommand=lambda a, b: show(self.y, a, b), xscrollcommand=lambda a, b: show(self.x, a, b)
        )
        self.empty = label(self, "", 14, fg=MUTED)
        if open_row:
            t.bind("<Double-1>", lambda e: open_row() if t.identify_row(e.y) else None)
            t.bind("<Return>", lambda e: open_row())
        t.tag_configure("stripe", background=color(("#F8FBFC", "#163244")))
        self.data = []

    def sort(self, k):
        self.direction = not self.direction if self.sort_key == k else False
        self.sort_key = k
        self.fill(self.data)

    def fill(self, records, empty="No records yet"):
        self.tree.delete(*self.tree.get_children())
        self.data = list(records)
        if self.sort_key:

            def value(row):
                raw = row.get(self.sort_key)
                try:
                    return (0, float(raw))
                except (TypeError, ValueError):
                    return (1, str(raw).casefold())

            self.data.sort(key=value, reverse=self.direction)
        for i, record in enumerate(self.data):
            values = [
                "  " + ("Unknown" if record.get(k) is None else str(record[k])) for k, _, _ in self.columns
            ]
            self.tree.insert("", "end", iid=str(i), values=values, tags=("stripe",) if i % 2 else ())
        self.empty.place_forget()
        if not records:
            self.empty.configure(text=empty)
            self.empty.place(relx=0.5, rely=0.6, anchor="center")

    def selected(self):
        return [self.data[int(i)] for i in self.tree.selection()]

    def one(self):
        rows = self.selected()
        if len(rows) != 1:
            raise Invalid("Select one record first.")
        return rows[0]


class Success(Modal):
    """Display committed values until the user acknowledges them."""

    def __init__(self, parent, title, message="", patient=None):
        super().__init__(parent, title, 470, 475 if patient else 310)
        self.patient = patient
        label(
            self, "  KERGA PMS", 13, True, INK, image=art("logo-transparent", 34, 32), compound="left"
        ).grid(row=0, column=0, pady=(18, 10))
        circle = frame(self, ("#119650", "#128550"), 32, width=64, height=64)
        circle.grid(row=1, column=0)
        circle.grid_propagate(False)
        label(circle, "", image=icon("check", "white", 38), width=38, height=38).grid(
            row=0, column=0, padx=13, pady=13
        )
        label(self, title, 20, True, INK, wraplength=420, justify="center").grid(
            row=2, column=0, pady=(11, 5)
        )
        label(self, message, 13, fg=MUTED, wraplength=400, justify="center").grid(row=3, column=0, padx=24)
        self.grid_rowconfigure(4, weight=1)
        if patient:
            box = frame(self, SOFT, 13)
            box.grid(row=4, column=0, padx=26, pady=(14, 0), sticky="ew")
            box.grid_columnconfigure(1, weight=1)
            for i, (key, caption) in enumerate(
                [
                    ("id", "Patient ID"),
                    ("name", "Full name"),
                    ("status", "Status"),
                    ("registered", "Registered"),
                ]
            ):
                label(box, caption, 12, fg=MUTED).grid(row=i, column=0, sticky="nw", padx=(16, 8), pady=6)
                text = patient[key]
                if key == "name" and len(text) > 38:
                    name = entry(box, width=210)
                    name.insert(0, text)
                    name._entry.configure(state="readonly", readonlybackground=color(CARD))
                    name.grid(row=i, column=1, padx=(0, 12), sticky="ew")
                else:
                    label(
                        box, text, 13, True, ACCENT if i == 0 else INK, wraplength=264, justify="right"
                    ).grid(row=i, column=1, padx=(0, 16), sticky="e", pady=6)
        self.done = button(self, "Done", self.close, height=44)
        self.done.grid(row=5, column=0, padx=28, pady=20, sticky="ew")
        self.bind("<Return>", lambda event: self.close())
        self.bind("<KP_Enter>", lambda event: self.close())
