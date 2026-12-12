"""Shared styling and widgets for the CustomTkinter presentation layer."""

import sys
from tkinter import ttk

import customtkinter as ctk

from config import APP_NAME, BACKGROUND, BORDER, GRAY, NAVY, TEAL, TEAL_DARK, TEXT, WHITE

FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else "Arial"


def font(size=13, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def text(parent, value, *, size=13, color=TEXT, weight="normal", **options):
    options.setdefault("height", size + 7)
    return ctk.CTkLabel(parent, text=value, font=font(size, weight), text_color=color, **options)


def card(parent, **options):
    return ctk.CTkFrame(parent, fg_color=WHITE, border_color=BORDER, border_width=1,
                        corner_radius=12, **options)


def button(parent, label, command, *, color=TEAL, hover=None, width=90, height=34, **options):
    return ctk.CTkButton(
        parent, text=label, command=command, width=width, height=height,
        fg_color=color, hover_color=hover or (TEAL_DARK if color == TEAL else NAVY),
        font=font(12, "bold"), corner_radius=7, **options,
    )


def secondary_button(parent, label, command, **options):
    return button(parent, label, command, color="#F0F5F9", hover="#E0EAF2",
                  text_color=NAVY, **options)


def entry(parent, **options):
    return ctk.CTkEntry(parent, height=34, fg_color=WHITE, border_color=BORDER,
                        text_color=TEXT, placeholder_text_color=GRAY, border_width=1,
                        corner_radius=7, font=font(), **options)


def combo(parent, values, **options):
    return ctk.CTkComboBox(
        parent, values=list(values), height=34, fg_color=WHITE, border_color=BORDER,
        button_color="#E6EFF4", button_hover_color="#DAE7EF", text_color=TEXT,
        dropdown_fg_color=WHITE, dropdown_hover_color="#E6EFF4", dropdown_text_color=TEXT,
        border_width=1, corner_radius=7, font=font(), dropdown_font=font(), state="readonly", **options,
    )


def configure_tables(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    size = float(root.tk.call("tk", "scaling")) / (4 / 3)
    style.configure(
        "CarePoint.Treeview", background=WHITE, fieldbackground=WHITE, foreground=TEXT,
        borderwidth=0, rowheight=round(33 * size), font=(FONT_FAMILY, 10),
    )
    style.configure(
        "CarePoint.Treeview.Heading", background="#EAF1F6", foreground=NAVY,
        borderwidth=0, relief="flat", padding=(7, 7), font=(FONT_FAMILY, 10, "bold"),
    )
    style.map("CarePoint.Treeview", background=[("selected", "#CDEBE7")],
              foreground=[("selected", NAVY)])
    style.map("CarePoint.Treeview.Heading", background=[("active", "#DCE9F1")])
    for orientation in ("Vertical", "Horizontal"):
        style.configure(f"CarePoint.{orientation}.TScrollbar", background="#D1DEE8",
                        activebackground="#B1C7D7", troughcolor="#F1F5F8", bordercolor=WHITE,
                        lightcolor="#D1DEE8", darkcolor="#D1DEE8", arrowcolor=GRAY)


class DataTable(ctk.CTkFrame):
    """A Treeview with alternating rows and scrollbars sized by grid."""

    def __init__(self, parent, columns, *, selection="browse", horizontal=False, rows=6):
        super().__init__(parent, fg_color=WHITE, corner_radius=0)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.keys = [column[0] for column in columns]
        self.tree = ttk.Treeview(self, columns=self.keys, show="headings", height=rows,
                                 selectmode=selection, style="CarePoint.Treeview")
        self.tree.grid(row=0, column=0, sticky="nsew")
        for key, label, width in columns:
            self.tree.heading(key, text=label, anchor="w")
            pixel_width = round(width * self._get_widget_scaling())
            self.tree.column(key, width=pixel_width, minwidth=pixel_width if horizontal else 36,
                             anchor="w")
        self.tree.tag_configure("striped", background="#F5F8FB")
        vertical = ttk.Scrollbar(self, command=self.tree.yview, orient="vertical",
                                 style="CarePoint.Vertical.TScrollbar")
        vertical.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=vertical.set)
        if horizontal:
            scrollbar = ttk.Scrollbar(self, command=self.tree.xview, orient="horizontal",
                                      style="CarePoint.Horizontal.TScrollbar")
            scrollbar.grid(row=1, column=0, sticky="ew")
            self.tree.configure(xscrollcommand=scrollbar.set)

    def fill(self, records, *, id_key=None):
        self.tree.delete(*self.tree.get_children())
        for index, record in enumerate(records):
            self.tree.insert("", "end", iid=str(record[id_key]) if id_key else None,
                             values=[record[key] for key in self.keys],
                             tags=("striped",) if index % 2 else ())


def page_heading(parent, title, description):
    frame = ctk.CTkFrame(parent, fg_color=BACKGROUND, corner_radius=0)
    text(frame, title, size=27, weight="bold").grid(row=0, column=0, sticky="w")
    text(frame, description, color=GRAY).grid(row=1, column=0, sticky="w", pady=(1, 0))
    return frame


def stat_card(parent, caption, value, accent=TEAL_DARK):
    frame = card(parent, width=120, height=76)
    line = ctk.CTkFrame(frame, fg_color=accent, width=4, height=36, corner_radius=2)
    line.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(13, 10), pady=13)
    text(frame, caption, size=12, color=GRAY, weight="bold").grid(row=0, column=1, sticky="w", pady=(9, 0))
    text(frame, f"{value:,}", size=26, weight="bold").grid(row=1, column=1, sticky="w", pady=(0, 9))
    return frame


def brand(parent, *, size=17, wraplength=110):
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    mark = ctk.CTkFrame(frame, width=33, height=33, corner_radius=9, fg_color=TEAL_DARK)
    mark.grid(row=0, column=0, rowspan=2, padx=(0, 9), sticky="w")
    mark.grid_propagate(False)
    mark.grid_columnconfigure(0, weight=1)
    mark.grid_rowconfigure(0, weight=1)
    text(mark, "+", size=23, color=WHITE, weight="bold").grid(row=0, column=0, sticky="nsew")
    text(frame, APP_NAME, size=size, color=WHITE, weight="bold", wraplength=wraplength,
         justify="left").grid(row=0, column=1, sticky="sw")
    return frame
