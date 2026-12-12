"""Input validation shared by all entry points."""

import re
from datetime import date

from config import BLOOD_GROUPS, GENDERS, MIN_PASSWORD_LENGTH, STATUSES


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


def validate_phone(value):
    phone = compact_phone(required(value, "Phone number"))
    if not re.fullmatch(r"(?:0|\+251)[1-9][0-9]{8}", phone):
        raise ValidationError("Enter an Ethiopian phone number such as 0912345678 or +251912345678.")
    return phone


def validate_patient(fields, *, patient_id=None):
    """Prepare editable patient fields and reject incomplete or invalid data."""
    patient_id = normalize_patient_id(patient_id if patient_id is not None else fields.get("patient_id"))
    full_name = required(fields.get("full_name"), "Full name")
    age_text = required(fields.get("age"), "Age")
    age_digits = age_text.lstrip("0") or "0"
    if not re.fullmatch(r"[0-9]{1,3}", age_digits) or int(age_digits) > 130:
        raise ValidationError("Age must be a whole number from 0 to 130.")
    gender = fields.get("gender")
    if gender not in GENDERS:
        raise ValidationError("Select a gender.")
    phone = validate_phone(fields.get("phone"))
    address = required(fields.get("address"), "Address")
    blood_group = str(fields.get("blood_group") or "").strip() or "Unknown"
    if blood_group not in BLOOD_GROUPS:
        raise ValidationError("Select a valid blood group.")
    status = fields.get("status", "Active")
    if status not in STATUSES:
        raise ValidationError("Select Active or Inactive for the patient status.")
    return {
        "patient_id": patient_id, "full_name": full_name, "age": int(age_digits),
        "gender": gender, "phone": phone, "address": address,
        "blood_group": blood_group, "status": status,
    }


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
