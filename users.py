"""Administrator controls for the original staff account service."""

from ui import INK, RED, Modal, button, confirm, entry, frame, label
from validation import Invalid


def staff_dialog(parent, app, row=None):
    win = Modal(parent, "User management", 590, 540)
    win.fields = {}
    label(win, "Edit account" if row else "New receptionist", 21, True, INK).grid(
        row=0, column=0, padx=26, pady=(22, 8), sticky="w"
    )
    for i, (k, name) in enumerate(
        [
            ("name", "Full name"),
            ("username", "Username"),
            ("password", "Password"),
            ("confirmation", "Confirm password"),
        ]
    ):
        label(win, name, 13, True, INK).grid(row=i * 2 + 1, column=0, padx=26, pady=(5, 2), sticky="w")
        hint = "Leave blank to keep password" if row else "At least 12 characters"
        widget = entry(win, hint if i >= 2 else "", show="•" if i >= 2 else "")
        if row and k in row:
            widget.insert(0, row[k])
        widget.grid(row=i * 2 + 2, column=0, padx=26, sticky="ew")
        win.fields[k] = widget
    error = label(win, "", 12, fg=RED, wraplength=520, justify="left")
    error.grid(row=9, column=0, padx=26, pady=7, sticky="w")
    actions = frame(win)
    actions.grid(row=10, column=0, padx=26, pady=10, sticky="ew")
    actions.grid_columnconfigure(1, weight=1)

    def finish(message):
        win.close()
        app.refresh()
        app.success(message, "The staff list is up to date.")

    def toggle():
        status = "Inactive" if row["status"] == "Active" else "Active"
        if confirm(win, "Change account status", f"Set {row['name']} to {status.lower()}?", "Confirm"):
            app.auth.set_account_status(row["id"], status)
            finish("Account status updated")

    if row and row["id"] != app.user.user_id:
        button(
            actions,
            "Deactivate" if row["status"] == "Active" else "Activate",
            toggle,
            kind="outline",
            width=126,
        ).grid(row=0, column=0)

    def save():
        data = [w.get() for w in win.fields.values()]
        try:
            if row:
                app.auth.edit_account(row["id"], *data)
                if row["id"] == app.user.user_id and data[2]:
                    win.close()
                    app.logout()
                    return
            else:
                app.auth.create_receptionist(*data)
        except Invalid as exc:
            error.configure(text=str(exc))
            return
        finish("Staff account saved")

    button(actions, "Cancel", win.close, kind="quiet").grid(row=0, column=2, padx=8)
    win.primary = button(actions, "Save account", save, "check", width=152)
    win.primary.grid(row=0, column=3)
    return win
