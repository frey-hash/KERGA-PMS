"""The class presentation plan is independent of KERGA user accounts."""

import json

from database import log
from ui import ACCENT, INK, MUTED, Modal, button, entry, frame, label
from validation import Invalid, field, person

NAMES = ["Frezer", "Guyo", "Firaol", "Anteneh", "Million"]
TOPICS = [
    "Desktop interface and navigation",
    "Registration and validation",
    "Records and appointments",
    "Database and recovery",
    "Accounts and reporting",
]


def assignments(clinic):
    """Return five [name, topic] pairs, using suggestions until the first edit."""
    with clinic.access("settings") as db:
        row = db.execute("SELECT value FROM settings WHERE name='presentation_team'").fetchone()
    if row:
        return json.loads(row[0])
    return [list(pair) for pair in zip(NAMES, TOPICS)]


def save_assignments(clinic, rows):
    """Store the agreed plan as one setting, with no access rights attached."""
    with clinic.access("settings", True, admin_only=True) as db:
        if len(rows) != 5:
            raise Invalid("Enter the five team members.")
        checked = [[person(name), field(topic, "Responsibility", 90)] for name, topic in rows]
        db.execute(
            "INSERT OR REPLACE INTO settings(name,value) VALUES('presentation_team',?)",
            (json.dumps(checked, ensure_ascii=False),),
        )
        log(db, clinic.actor, "Presentation plan updated", module="Settings")


def edit_team(app):
    win = Modal(app, "Presentation team", 805, 535)
    label(win, "Presentation team", 22, True, INK).grid(row=0, column=0, sticky="w", padx=25, pady=(20, 6))
    label(
        win,
        "Edit either column. Swap a responsibility with the row below. The last row swaps with the first.",
        13,
        fg=MUTED,
        wraplength=740,
        justify="left",
    ).grid(row=1, column=0, sticky="w", padx=25)
    grid = frame(win)
    grid.grid(row=2, column=0, sticky="ew", padx=25, pady=17)
    grid.grid_columnconfigure(1, weight=1)
    for i, heading in enumerate(("Student", "Proposed responsibility", "")):
        label(grid, heading, 12, True, ACCENT).grid(row=0, column=i, sticky="w", pady=(0, 5))
    win.fields = []

    def swap(i):
        first = win.fields[i][1]
        second = win.fields[(i + 1) % 5][1]
        a, b = first.get(), second.get()
        first.delete(0, "end")
        second.delete(0, "end")
        first.insert(0, b)
        second.insert(0, a)

    for i, (name, topic) in enumerate(assignments(app.clinic)):
        member = entry(grid, width=187)
        role = entry(grid, width=355)
        member.insert(0, name)
        role.insert(0, topic)
        member.grid(row=i + 1, column=0, pady=6, padx=(0, 10))
        role.grid(row=i + 1, column=1, pady=6, padx=(0, 10), sticky="ew")
        button(grid, "Swap ↓" if i < 4 else "Swap ↑ 1", lambda n=i: swap(n), kind="soft", width=104).grid(
            row=i + 1, column=2
        )
        win.fields.append((member, role))
    win.swap = swap
    label(
        win, "Planning only. This does not change staff accounts, permissions or authorship.", 12, fg=MUTED
    ).grid(row=3, column=0, padx=25, sticky="w")

    def save():
        save_assignments(app.clinic, [(name.get(), topic.get()) for name, topic in win.fields])
        win.close()
        app.success("Team plan saved", "The revised responsibilities are in Settings.")

    win.save = button(win, "Save team", save, "check", width=156)
    win.save.grid(row=4, column=0, padx=25, pady=17, sticky="e")
    button(win, "Cancel", win.close, kind="outline", width=104).grid(
        row=4, column=0, padx=25, pady=17, sticky="w"
    )
    return win
