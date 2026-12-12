"""SQLite schema and transaction management."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from config import DATABASE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    password_iterations INTEGER NOT NULL CHECK (password_iterations > 0),
    role TEXT NOT NULL CHECK (role IN ('admin', 'receptionist')),
    account_status TEXT NOT NULL CHECK (account_status IN ('Active', 'Inactive')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS patients (
    patient_id TEXT NOT NULL PRIMARY KEY COLLATE NOCASE,
    full_name TEXT NOT NULL,
    age INTEGER NOT NULL CHECK (typeof(age) = 'integer' AND age BETWEEN 0 AND 130),
    gender TEXT NOT NULL CHECK (gender IN ('Male', 'Female', 'Other')),
    phone TEXT NOT NULL,
    address TEXT NOT NULL,
    blood_group TEXT NOT NULL DEFAULT 'Unknown'
        CHECK (blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'Unknown')),
    status TEXT NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Inactive')),
    registered_date TEXT NOT NULL,
    registered_by INTEGER REFERENCES users(user_id)
);

CREATE INDEX IF NOT EXISTS patients_registration_date ON patients(registered_date);
"""


class Database:
    """Open a fresh connection for each operation and close it on exit."""

    def __init__(self, path=DATABASE_PATH):
        self.path = Path(path).resolve()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction(write=True) as connection:
            for statement in SCHEMA.strip().split(";"):
                if statement.strip():
                    connection.execute(statement)

    @contextmanager
    def transaction(self, *, write=False):
        """Commit successful work and roll back if any statement fails."""
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.create_function("casefold", 1, str.casefold, deterministic=True)
            # Reserve the write lock before checking permissions or invariants.
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with connection:
                yield connection
        finally:
            connection.close()
