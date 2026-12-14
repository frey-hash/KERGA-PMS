"""Copy only verified rows from a compatible SQLite backup. Never run its schema."""

import sqlite3
from contextlib import closing
from pathlib import Path

from config import TIMEOUTS
from database import Authorized, log
from migration import snapshot, verify
from validation import Invalid, choice

# Parents come before children for insertion. Delete in the reverse order.
TABLES = (
    "users",
    "counters",
    "issued",
    "settings",
    "patients",
    "doctors",
    "appointments",
    "medical",
    "bills",
    "payments",
    "logs",
)


def structure(db):
    return sorted(
        tuple(row)
        for row in db.execute("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")
    )


def validate_source(db, source):
    """Use an open read transaction to prevent the validated rows from changing."""
    source.execute("PRAGMA trusted_schema=OFF")
    source.execute("BEGIN")
    if source.execute("PRAGMA user_version").fetchone()[0] != 2 or structure(source) != structure(db):
        raise Invalid("Select a matching KERGA 2.0 backup. Upgrade older copies separately first.")
    verify(source)
    accounts = source.execute("SELECT * FROM users WHERE role='admin' AND account_status='Active'")
    for user in accounts:
        try:
            if (
                user["username"].strip()
                and 1 <= user["password_iterations"] <= 10000000
                and len(bytes.fromhex(user["password_hash"])) == 32
                and len(bytes.fromhex(user["password_salt"])) >= 16
            ):
                break
        except (ValueError, TypeError, AttributeError):
            continue
    else:
        raise Invalid("The backup needs an active administrator with valid credential fields.")
    settings = dict(source.execute("SELECT name,value FROM settings"))
    from samples import sample_state

    if ("sample_state" in settings) != bool(sample_state(db)):
        raise Invalid("Demo and standard backups must stay in their own workspaces.")
    if settings.get("lock_minutes") not in TIMEOUTS or settings.get("slot_minutes") not in {
        str(i) for i in range(5, 181)
    }:
        raise Invalid("This backup has invalid security or scheduling settings.")


class Recovery(Authorized):
    def timeout(self):
        with self.access("settings") as db:
            return int(db.execute("SELECT value FROM settings WHERE name='lock_minutes'").fetchone()[0])

    def set_timeout(self, minutes):
        with self.access("settings", True, admin_only=True) as db:
            choice(str(minutes), TIMEOUTS, "timeout")
            db.execute("UPDATE settings SET value=? WHERE name='lock_minutes'", (str(minutes),))
            log(db, self.actor, "Session timeout changed", str(minutes))

    def backup(self, destination):
        path = Path(destination)
        with self.access("settings", True, admin_only=True) as db:
            path.touch(mode=0o600, exist_ok=False)
            try:
                with (
                    closing(sqlite3.connect(self.database.path)) as source,
                    closing(sqlite3.connect(path)) as target,
                ):
                    source.backup(target)
                    verify(target)
                log(db, self.actor, "Database backed up")
            except Exception:
                path.unlink(missing_ok=True)
                raise

    def restore(self, filename, password, *, confirmed=False):
        """Reauthenticate and restore in one transaction. Return the safety copy path."""
        with self.access("settings", True, admin_only=True) as db:
            if confirmed is not True:
                raise Invalid("Explicit confirmation is required to replace current data.")
            self.auth.check_password(db, password)
            path = Path(filename).resolve()
            if not path.is_file() or path.samefile(self.database.path):
                raise Invalid("Choose a separate backup file.")
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as source:
                source.row_factory = sqlite3.Row
                validate_source(db, source)
                safety = snapshot(self.database.path, "pre-restore")
                previous = db.execute("SELECT max(auth_version) FROM users").fetchone()[0]
                for table in reversed(TABLES):
                    db.execute(f"DELETE FROM {table}")
                for table in TABLES:
                    rows = source.execute(f"SELECT * FROM {table} ORDER BY rowid")
                    marks = ",".join("?" for column in rows.description)
                    db.executemany(f"INSERT INTO {table} VALUES({marks})", rows)
                # Invalidate sessions from both databases even if IDs overlap.
                db.execute("UPDATE users SET auth_version=max(auth_version,?)+1", (previous,))
                verify(db)
                log(
                    db,
                    self.actor,
                    "Database restored",
                    detail="Initiated by prior administrator " + self.user.username,
                )
        self.auth.logout()
        return safety
