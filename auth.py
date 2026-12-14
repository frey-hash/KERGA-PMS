"""Password hashing, authentication, and staff account management."""

import hashlib
import hmac
import secrets
import sqlite3
import time
from dataclasses import dataclass
from datetime import date

from config import ADMIN, PASSWORD_ITERATIONS, RECEPTIONIST, STATUSES
from database import log
from validation import ValidationError, normalize_username, required, validate_account, validate_password

LOGIN_ERROR = "Sign-in failed. Check credentials or wait one minute after repeated attempts."
PUBLIC_FIELDS = "user_id, full_name, username, role, account_status, created_at"


class AuthenticationError(ValueError):
    """A sign-in attempt failed."""


class AccessDenied(PermissionError):
    """An operation was attempted without the required active account."""


@dataclass(frozen=True)
class User:
    user_id: int
    full_name: str
    username: str
    role: str
    account_status: str
    created_at: str


def password_digest(password, salt, iterations):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)


def password_record(password):
    salt = secrets.token_bytes(32)
    digest = password_digest(password, salt, PASSWORD_ITERATIONS)
    return digest.hex(), salt.hex(), PASSWORD_ITERATIONS


class AuthService:
    """Keep the signed-in identity in memory and check active access in SQLite."""

    def __init__(self, database):
        self.database = database
        self._user_id = None
        self._version = None

    def needs_setup(self):
        with self.database.transaction() as connection:
            return connection.execute("SELECT 1 FROM users WHERE role = ?", (ADMIN,)).fetchone() is None

    def setup_admin(self, full_name, username, password, confirmation):
        full_name, username = validate_account(full_name, username)
        validate_password(password, confirmation)
        credentials = password_record(password)
        with self.database.transaction(write=True) as connection:
            if connection.execute("SELECT 1 FROM users WHERE role = ?", (ADMIN,)).fetchone():
                raise AccessDenied("Administrator setup has already been completed.")
            code = self._insert_user(connection, full_name, username, credentials, ADMIN)
            log(connection, code, "Administrator created", code)
            if self.database.is_demo:
                from samples import seed

                seed(connection, code)
            return code

    def login(self, username, password):
        self.logout()
        username = normalize_username(username)
        required(password, "Password")
        with self.database.transaction() as connection:
            row = connection.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if row is None:
            # Do comparable work when a username is unknown.
            password_digest(password, b"\0" * 32, PASSWORD_ITERATIONS)
            with self.database.transaction(write=True) as db:
                log(db, 0, "Sign-in failed", result="Failure")
            raise AuthenticationError(LOGIN_ERROR)
        candidate = password_digest(password, bytes.fromhex(row["password_salt"]), row["password_iterations"])
        valid = hmac.compare_digest(candidate, bytes.fromhex(row["password_hash"]))
        with self.database.transaction(write=True) as db:
            current = db.execute("SELECT * FROM users WHERE user_id=?", (row["user_id"],)).fetchone()
            if not current or current["auth_version"] != row["auth_version"]:
                raise AuthenticationError(LOGIN_ERROR)
            if current["retry_after"] > time.time():
                valid = False
            if valid and current["account_status"] == "Active":
                db.execute("UPDATE users SET failures=0,retry_after=0 WHERE user_id=?", (row["user_id"],))
                log(db, current["user_id"], "Signed in")
                signed_in = True
            else:
                signed_in = False
                failures = current["failures"] + 1
                retry = max(current["retry_after"], int(time.time()) + 60 if failures >= 5 else 0)
                db.execute(
                    "UPDATE users SET failures=?, retry_after=? WHERE user_id=?",
                    (0 if retry else failures, retry, row["user_id"]),
                )
                log(db, row["user_id"], "Sign-in failed", result="Failure")
        if signed_in:
            # Only expose a session after the login audit transaction commits.
            self._user_id = current["user_id"]
            self._version = current["auth_version"]
            return User(**{field: current[field] for field in User.__dataclass_fields__})
        raise AuthenticationError(LOGIN_ERROR)

    def check_password(self, db, password):
        user = self.require_user(db)
        row = db.execute("SELECT * FROM users WHERE user_id=?", (user.user_id,)).fetchone()
        digest = password_digest(password, bytes.fromhex(row["password_salt"]), row["password_iterations"])
        if not hmac.compare_digest(digest, bytes.fromhex(row["password_hash"])):
            raise ValidationError("The current password is incorrect.")

    def change_password(self, current, password, confirmation):
        with self.database.transaction(True) as db:
            self.check_password(db, current)
            validate_password(password, confirmation)
            self._reset(db, self._user_id, password)
        self.logout()

    def session_key(self):
        return self._user_id, self._version

    def still_active(self, key):
        with self.database.transaction() as db:
            row = db.execute(
                "SELECT 1 FROM users WHERE user_id=? AND auth_version=? AND account_status='Active'", key
            ).fetchone()
            return bool(row)

    def logout(self):
        self._user_id = None
        self._version = None

    def current_user(self):
        with self.database.transaction() as connection:
            return self.require_user(connection)

    def require_user(self, connection, *, admin_only=False):
        """Check database-backed permissions inside the caller's transaction."""
        row = connection.execute(
            f"SELECT {PUBLIC_FIELDS} FROM users WHERE user_id = ? AND account_status = ? AND auth_version = ?",
            (self._user_id, "Active", self._version),
        ).fetchone()
        if row is None:
            self.logout()
            raise AccessDenied("Sign in with an active account to continue.")
        if admin_only and row["role"] != ADMIN:
            raise AccessDenied("This operation requires an administrator.")
        return User(**dict(row))

    def create_receptionist(self, full_name, username, password, confirmation):
        with self.database.transaction(write=True) as connection:
            self.require_user(connection, admin_only=True)
            full_name, username = validate_account(full_name, username)
            validate_password(password, confirmation)
            credentials = password_record(password)
            code = self._insert_user(connection, full_name, username, credentials, RECEPTIONIST)
            log(connection, self._user_id, "Created receptionist", code)
            return code

    @staticmethod
    def _insert_user(connection, full_name, username, credentials, role):
        try:
            return connection.execute(
                """INSERT INTO users (full_name, username, password_hash, password_salt,
                   password_iterations, role, account_status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (full_name, username, *credentials, role, "Active", date.today().isoformat()),
            ).lastrowid
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
                raise ValidationError("That username is already in use.") from error
            raise

    def list_users(self, search=""):
        with self.database.transaction() as connection:
            self.require_user(connection, admin_only=True)
            term = search.strip().casefold()
            rows = connection.execute(
                f"""SELECT {PUBLIC_FIELDS} FROM users
                    WHERE instr(casefold(full_name), ?) > 0 OR instr(username, ?) > 0
                    ORDER BY casefold(full_name), username""",
                (term, term),
            ).fetchall()
            return [User(**dict(row)) for row in rows]

    def update_user(self, user_id, full_name, username):
        self.edit_account(user_id, full_name, username, "", "")

    def edit_account(self, user_id, full_name, username, password, confirmation):
        with self.database.transaction(write=True) as connection:
            self.require_user(connection, admin_only=True)
            self._get_account(connection, user_id)
            full_name, username = validate_account(full_name, username)
            if password or confirmation:
                validate_password(password, confirmation)
                self._reset(connection, user_id, password)
            log(connection, self._user_id, "Staff details updated", user_id)
            try:
                connection.execute(
                    "UPDATE users SET full_name = ?, username = ? WHERE user_id = ?",
                    (full_name, username, user_id),
                )
            except sqlite3.IntegrityError as error:
                if error.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
                    raise ValidationError("That username is already in use.") from error
                raise

    def reset_password(self, user_id, password, confirmation):
        with self.database.transaction(write=True) as connection:
            self.require_user(connection, admin_only=True)
            self._get_account(connection, user_id)
            validate_password(password, confirmation)
            self._reset(connection, user_id, password)

    def _reset(self, connection, user_id, password):
        connection.execute(
            """UPDATE users SET password_hash = ?, password_salt = ?, password_iterations = ?,
               auth_version=auth_version+1, failures=0, retry_after=0
               WHERE user_id = ?""",
            (*password_record(password), user_id),
        )

        log(connection, self._user_id, "Password reset", user_id)

    def set_account_status(self, user_id, status):
        with self.database.transaction(write=True) as connection:
            self.require_user(connection, admin_only=True)
            user = self._get_account(connection, user_id)
            if status not in STATUSES:
                raise ValidationError("Select a valid account status.")
            if status == "Inactive" and user["role"] == ADMIN and user["account_status"] == "Active":
                active_admins = connection.execute(
                    "SELECT COUNT(*) FROM users WHERE role = ? AND account_status = ?", (ADMIN, "Active")
                ).fetchone()[0]
                if active_admins == 1:
                    raise ValidationError("The last active administrator cannot be deactivated.")
            connection.execute(
                "UPDATE users SET auth_version=auth_version+1, account_status = ? WHERE user_id = ?",
                (status, user_id),
            )

            log(connection, self._user_id, "Account " + status.lower(), user_id)

    @staticmethod
    def _get_account(connection, user_id):
        row = connection.execute(
            "SELECT role, account_status FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row is None:
            raise ValidationError("That account no longer exists.")
        return row


# Wrappers for scripted demos and integration tests use the same login path as the GUI.
def setup(database, *args):
    return AuthService(database).setup_admin(*args)


def authenticate(database, username, password):
    from clinic import Clinic

    auth = AuthService(database)
    auth.login(username, password)
    return Clinic(database, auth)


def needs_setup(database):
    return AuthService(database).needs_setup()
