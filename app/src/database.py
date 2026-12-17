"""SQLite schema and transaction management."""

import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from config import ADMIN, PREFIX, RECEPTION_PAGES, RECEPTION_WRITE, default_path
from validation import Invalid

ID_ERROR = "A patient with this ID already exists. Please review the existing patient records."


def now():
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def log(db, actor, action, target="", detail="", module=None, result="Success"):
    """Use the caller's transaction so a failed write leaves no success event."""
    if not module:
        module = "Accounts"
        for word, area in (
            ("patient", "Patients"),
            ("doctor", "Doctors"),
            ("appointment", "Appointments"),
            ("slot", "Settings"),
            ("medical", "Visits"),
            ("bill", "Billing"),
            ("payment", "Billing"),
            ("report", "Reports"),
            ("database", "Database"),
            ("timeout", "Settings"),
            ("session", "Security"),
            ("sign", "Security"),
        ):
            if word in action.casefold():
                module = area
                break
    db.execute(
        "INSERT INTO logs(stamp, actor, action, target, detail, module, result) VALUES(?,?,?,?,?,?,?)",
        (now(), actor, action, target, detail, module, result),
    )


def get(db, table, record_id):
    if table not in PREFIX:
        raise Invalid("Unknown record type.")
    item = db.execute(f"SELECT * FROM {table} WHERE id=?", (record_id,)).fetchone()
    if not item:
        raise Invalid(f"Record {record_id or 'selection'} is unavailable. Refresh and try again.")
    return dict(item)


def allocate(db, table, explicit=None):
    prefix = PREFIX[table]
    db.execute("INSERT OR IGNORE INTO counters(kind) VALUES(?)", (table,))
    last = db.execute("SELECT last FROM counters WHERE kind=?", (table,)).fetchone()[0]
    code = explicit if explicit is not None else f"{prefix}-{last + 1:06d}"
    try:
        db.execute("INSERT INTO issued VALUES(?,?)", (table, code))
    except sqlite3.IntegrityError:
        raise Invalid(ID_ERROR if table == "patients" else "This ID has already been issued.") from None
    match = re.fullmatch(prefix + "-([0-9]{1,17})", code, re.IGNORECASE)
    if match:
        db.execute("UPDATE counters SET last=max(last,?) WHERE kind=?", (int(match[1]), table))
    return code


def store(db, table, values, previous=None, explicit=None):
    # Only service-defined table and field names enter the query text.
    if table not in PREFIX:
        raise Invalid("Unknown record type.")
    if previous:
        code = previous["id"]
        assignments = ", ".join(f"{k}=?" for k in values)
        db.execute(
            f"UPDATE {table} SET {assignments}, revision=revision+1 WHERE id=?", (*values.values(), code)
        )
    else:
        code = allocate(db, table, explicit)
        columns = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        db.execute(f"INSERT INTO {table}(id,{columns}) VALUES(?,{marks})", (code, *values.values()))
    return code


def check_version(db, table, original):
    if original is None:
        return None
    saved = get(db, table, original["id"])
    if saved["revision"] != original["revision"]:
        raise Invalid("This record changed in another window. Refresh before making changes.")
    return saved


class Database:
    """Open a fresh connection for each operation and close it on exit."""

    def __init__(self, path=None, *, demo=False):
        from config import demo_path

        self.path = Path(path or default_path()).resolve()

        self.request_demo = demo or (path is None and self.path == demo_path().resolve())
        self.initialize()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction(write=True) as connection:
            from migration import initialize

            fresh = not connection.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
            initialize(self, connection)
            if fresh and self.request_demo:
                connection.execute("INSERT INTO settings VALUES('sample_state','new')")
            self.is_demo = (
                connection.execute("SELECT 1 FROM settings WHERE name='sample_state'").fetchone() is not None
            )
            if self.request_demo and not self.is_demo:
                raise Invalid(
                    "An unmarked database occupies the demo path. Keep it safe and select another path."
                )

    @contextmanager
    def transaction(self, write=False):
        """Commit successful work and roll back if any statement fails."""
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            from validation import age

            connection.create_function("age_years", 1, lambda dob: age(dob) if dob else None)
            connection.create_function("casefold", 1, str.casefold, deterministic=True)
            # Reserve the write lock before checking permissions or invariants.
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with connection:
                yield connection
        finally:
            connection.close()


class SessionExpired(Invalid):
    pass


class Authorized:
    def __init__(self, database, auth):
        self.database = database
        self.auth = auth
        self.user = auth.current_user()

    @property
    def admin(self):
        return self.user.role == ADMIN

    @property
    def actor(self):
        return self.user.user_id

    def allowed(self, page, write=False):
        return self.admin or page in (RECEPTION_WRITE if write else RECEPTION_PAGES)

    @contextmanager
    def access(self, page, write=False, admin_only=False):
        from auth import AccessDenied

        with self.database.transaction(write) as db:
            try:
                current = self.auth.require_user(db)
            except AccessDenied as error:
                raise SessionExpired(str(error)) from error
            if self.actor != current.user_id or current.role != self.user.role:
                raise SessionExpired("Please sign in again.")
            if (admin_only and not self.admin) or not self.allowed(page, write):
                raise Invalid("This operation requires an administrator.")
            try:
                yield db
            except sqlite3.IntegrityError as error:
                if "FOREIGN KEY" in str(error):
                    raise Invalid("Linked records exist. Change the status instead of deleting.") from error
                raise
