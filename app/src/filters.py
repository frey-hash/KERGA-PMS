"""Additional field and date filters shared by record tables."""

from ui import INK, Modal, button, entry, label
from validation import key, validate_date_range

FIELDS = {
    "doctors": [("specialty", "Specialization")],
    "appointments": [("patient", "Patient name or ID"), ("doctor", "Doctor name or ID")],
    "medical": [("patient", "Patient name or ID"), ("doctor", "Doctor name or ID")],
    "bills": [("patient", "Patient name or ID")],
    "logs": [("username", "Username or staff ID"), ("action", "Action"), ("module", "Module")],
}
DATES = {
    "doctors": "registered",
    "appointments": "date",
    "medical": "visit",
    "bills": "billed",
    "logs": "stamp",
}


def accepts(table, row, filters):
    if not filters:
        return True
    day = (row[DATES[table]] or "")[:10]
    for field, term in filters.items():
        if field == "from":
            if day < term:
                return False
        elif field == "to":
            if not day or day > term:
                return False
        else:
            identifier = "actor" if field == "username" else field + "_id"
            if key(term) not in key(row[field]) and key(term) not in key(row.get(identifier)):
                return False
    return True


def open_filters(page):
    win = Modal(page, "Filter records", 465, 545)
    label(win, "Filter records", 20, True, INK).grid(row=0, column=0, padx=24, pady=15, sticky="w")
    fields = {}
    for i, (name, title) in enumerate(FIELDS[page.table] + [("from", "From date"), ("to", "To date")]):
        label(win, title, 12, True).grid(row=1 + i * 2, column=0, padx=24, pady=(7, 3), sticky="w")
        field = entry(win, "YYYY-MM-DD" if name in ("from", "to") else "")
        field.grid(row=2 + i * 2, column=0, padx=24, sticky="ew")
        field.insert(0, page.extra.get(name, ""))
        fields[name] = field

    def apply():
        params = {name: w.get().strip() for name, w in fields.items() if w.get().strip()}
        validate_date_range(params.get("from"), params.get("to"))
        page.extra = params
        page.filter()
        win.close()

    button(win, "Apply filters", apply).grid(row=11, column=0, sticky="ew", padx=24, pady=20)
    return win
