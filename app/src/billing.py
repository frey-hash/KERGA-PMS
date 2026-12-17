"""Payment dialog and on-screen receipt for a selected bill."""

from datetime import date

from config import METHODS, SLOGAN
from database import SessionExpired
from ui import (
    ACCENT,
    BG,
    CARD,
    INK,
    MUTED,
    RED,
    SOFT,
    Grid,
    Modal,
    art,
    button,
    combo,
    entry,
    frame,
    label,
)
from validation import Invalid


def payment(parent, app, bill, refresh):
    if bill["status"] in ("Paid", "Cancelled"):
        raise Invalid("Select a bill with a remaining balance.")
    win = Modal(parent, "Record payment", 465, 460)
    label(win, "Record payment", 21, True, INK).grid(row=0, column=0, sticky="w", padx=24, pady=(22, 6))
    label(win, f"{bill['id']}    ·    ETB {bill['balance']} due", 14, True, ACCENT).grid(
        row=1, column=0, sticky="w", padx=24
    )
    win.amount = entry(win, "0.00")
    win.method = combo(win, METHODS, "")
    win.day = entry(win, "YYYY-MM-DD")
    win.day.insert(0, str(date.today()))
    for i, (caption, widget) in enumerate(
        [("Payment (ETB)", win.amount), ("Method", win.method), ("Payment date", win.day)]
    ):
        label(win, caption, 12, True).grid(row=2 + 2 * i, column=0, padx=24, pady=(12, 3), sticky="w")
        widget.grid(row=3 + 2 * i, column=0, padx=24, sticky="ew")
    error = label(win, "", 12, fg=RED, wraplength=410)
    error.grid(row=8, column=0, padx=24, pady=9, sticky="w")

    def submit():
        try:
            app.clinic.pay(bill, win.amount.get(), win.method.get(), win.day.get())
        except SessionExpired:
            raise
        except Invalid as exc:
            error.configure(text=str(exc))
            return
        win.close()
        refresh()
        app.success("Payment recorded", f"Bill ID  ·  {bill['id']}")

    win.submit = button(win, "Record payment", submit, "check")
    win.submit.grid(row=9, column=0, sticky="ew", padx=24, pady=8)
    return win


def receipt(parent, app, code):
    """Read current totals and show every entry, including migrated balances."""
    bill = app.clinic.find("bills", code)
    history = app.clinic.history(code)
    win = Modal(parent, "Receipt preview", 680, 592)
    win.grid_rowconfigure(4, weight=1)
    header = frame(win)
    header.grid(row=0, column=0, padx=26, pady=(22, 14), sticky="ew")
    header.grid_columnconfigure(0, weight=1)
    label(header, "  KERGA PMS", 22, True, INK, image=art("logo-transparent", 48, 43), compound="left").grid(
        row=0, column=0, sticky="w"
    )
    label(
        header, "  " + bill["status"] + "  ", 13, True, ACCENT, fg_color=SOFT, height=34, corner_radius=17
    ).grid(row=0, column=1)
    summary = frame(win, BG, 12)
    summary.grid(row=1, column=0, sticky="ew", padx=24)
    summary.grid_columnconfigure(0, weight=1)
    label(summary, "BILL   /   " + code, 12, True, ACCENT).grid(
        row=0, column=0, sticky="w", padx=17, pady=(11, 3)
    )
    label(summary, bill["billed"], 12, fg=MUTED).grid(row=0, column=1, padx=17, pady=(11, 3))
    label(summary, bill["patient"], 16, True, INK, wraplength=430, justify="left").grid(
        row=1, column=0, padx=17, sticky="w"
    )
    label(summary, bill["patient_id"], 12, True, INK).grid(row=1, column=1, padx=17)
    label(summary, bill["service"], 13, fg=MUTED, wraplength=565, justify="left").grid(
        row=2, column=0, columnspan=2, padx=17, pady=(3, 13), sticky="w"
    )
    amounts = frame(win)
    amounts.grid(row=2, column=0, sticky="ew", padx=24, pady=16)
    amounts.grid_columnconfigure((0, 1, 2), weight=1, uniform="money")
    for i, (key, name) in enumerate([("total", "Amount"), ("paid", "Paid"), ("balance", "Balance")]):
        tile = frame(amounts, SOFT if i == 2 else CARD, 12, 1)
        tile.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 0 if i == 2 else 5))
        label(tile, name + "  ·  ETB", 12, fg=MUTED).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 3))
        label(tile, bill[key], 19 if len(bill[key]) <= 10 else 13, True, ACCENT if i == 2 else INK).grid(
            row=1, column=0, sticky="w", padx=14, pady=(0, 11)
        )
    label(win, "Payment history", 15, True, INK).grid(row=3, column=0, sticky="w", padx=26, pady=(7, 10))
    grid = Grid(
        win,
        [
            ("paid_on", "Date", 117),
            ("method", "Method", 170),
            ("amount", "ETB", 110),
            ("recorded_by", "Staff ID", 95),
        ],
        height=3,
    )
    grid.grid(row=4, column=0, sticky="nsew", padx=25)
    for item in history:
        if item["opening"]:
            item["method"] = "Opening amount"
    grid.fill(history, "No payments recorded")
    footer = frame(win)
    footer.grid(row=5, column=0, sticky="ew", padx=26, pady=20)
    footer.grid_columnconfigure(0, weight=1)
    label(footer, SLOGAN, 12, fg=MUTED).grid(row=0, column=0, sticky="w")
    button(footer, "Done", win.close, width=157, height=40).grid(row=0, column=1)
    return win
