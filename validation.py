"""Input validation shared by all entry points."""

import re
import unicodedata as ud
from datetime import date, datetime
from decimal import Decimal

from config import MIN_PASSWORD_LENGTH


class ValidationError(ValueError):
    """An input error that can be shown to the user."""


def required(value, label):
    value = str(value if value is not None else "").strip()
    if not value:
        raise ValidationError(f"{label} is required.")
    return value


def normalize_patient_id(value):
    return required(value, "Patient ID").upper()


def normalize_username(value):
    return required(value, "Username").casefold()


def validate_account(full_name, username):
    full_name = required(full_name, "Full name")
    username = normalize_username(username)
    if not re.fullmatch(r"[a-z0-9._-]{1,40}", username, flags=re.ASCII):
        raise ValidationError("Use up to 40 letters, numbers, dots, underscores or hyphens for the username.")
    return full_name, username


def validate_password(password, confirmation):
    if not password or len(password) < MIN_PASSWORD_LENGTH or not password.strip():
        raise ValidationError(f"Enter a password with at least {MIN_PASSWORD_LENGTH} characters.")
    if password != confirmation:
        raise ValidationError("The passwords do not match.")


def compact_phone(value):
    return re.sub(r"[\s().-]", "", value)


def validate_date_range(start, end):
    """Return inclusive ISO dates, using None for omitted endpoints."""
    dates = []
    for value, label in ((start, "From date"), (end, "To date")):
        value = (value or "").strip()
        if value:
            try:
                if date.fromisoformat(value).isoformat() != value:
                    raise ValueError
            except ValueError:
                raise ValidationError(f"{label} must be a valid date in YYYY-MM-DD format.") from None
        dates.append(value or None)
    start, end = dates
    if start and end and start > end:
        raise ValidationError("From date must be on or before To date.")
    return start, end


Invalid = ValidationError


def clean(value):
    return " ".join(ud.normalize("NFC", str(value if value is not None else "")).split())


def key(value):
    return clean(value).casefold()


def field(value, label, limit=160, required=True):
    s = clean(value)
    if required and not s:
        raise Invalid(f"{label} is required.")
    if len(s) > limit or "\x00" in s:
        raise Invalid(f"Check {label.lower()} (maximum {limit} characters).")
    return s


def person(value):
    name = field(value, "Full name")
    if not any(c.isalpha() for c in name) or any(
        ud.category(c)[0] not in "LM" and c not in " .'-’፡" for c in name
    ):
        raise Invalid("Use letters, spaces, apostrophes or hyphens for the full name.")
    return name


def choice(value, allowed, label):
    if value not in allowed:
        raise Invalid(f"Choose a valid {label}.")
    return value


def phone(value):
    number = re.sub(r"[\s()\-]", "", clean(value))
    match = re.fullmatch(r"(?:0|\+251)((?:[79][0-9]|11|22|25|33|34|46|47|57|58)[0-9]{7})", number)
    if not match:
        raise Invalid("Enter an Ethiopian phone number, e.g. 0912 345 678 or +251 712 345 678.")
    return "+251" + match.group(1)


def iso(value, label="Date"):
    s = clean(value)
    try:
        d = date.fromisoformat(s)
        if d.isoformat() == s:
            return d
    except ValueError:
        pass
    raise Invalid(f"{label} must be a valid date in YYYY-MM-DD format.")


def age(dob, today=None):
    if not dob:
        return "Unknown"
    born = iso(dob, "Date of birth")
    now = today or date.today()
    if born > now:
        raise Invalid("Date of birth cannot be in the future.")
    years = now.year - born.year - ((now.month, now.day) < (born.month, born.day))
    if years > 130:
        raise Invalid("Please check the birth date. Maximum age is 130 years.")
    return years


def slot(day, hour):
    d = iso(day, "Appointment date")
    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", clean(hour)):
        raise Invalid("Use a valid 24-hour time, e.g. 13:30.")
    return datetime.combine(d, datetime.strptime(clean(hour), "%H:%M").time())


def cents(value):
    s = clean(value)
    if not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,2})?", s):
        raise Invalid("Enter a non-negative ETB amount with at most two decimal places.")
    return int(Decimal(s) * 100)


def money(n):
    return f"{n // 100}.{n % 100:02d}"


class ActionReview(Invalid):
    """Ask outside a write transaction. Recheck the exact records on retry."""

    def __init__(self, message, ticket):
        super().__init__(message)
        self.ticket = ticket


def narrative(value, label, required=True):
    """Retain line breaks in clinical notes."""
    text = str(value or "").strip()
    field(text, label, 2000, required)
    if len(text) > 2000:
        raise Invalid(f"{label} is limited to 2000 characters.")
    return text
