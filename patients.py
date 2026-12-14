"""Registration, staged duplicate review and atomic final save."""

from dataclasses import dataclass

import validation as v
from config import BLOOD, GENDERS, PATIENT_STATUS
from database import Authorized, check_version, log, now, store


@dataclass(frozen=True)
class Review:
    subject: tuple
    matches: tuple


class DuplicateReview(v.Invalid):
    def __init__(self, proposed, rows):
        super().__init__("Review the matching patients before continuing.")
        self.rows = rows
        self.level = max(r["level"] for r in rows)
        self.ticket = Review(proposed, tuple((r["id"], r["revision"], r["level"]) for r in rows))


def demographics(data):
    dob = v.field(data.get("dob"), "Date of birth")
    v.age(dob)
    name = v.person(data.get("name"))
    return dict(
        name=name,
        name_key=v.key(name),
        dob=dob,
        phone=v.phone(data.get("phone")),
        gender=v.choice(data.get("gender"), GENDERS, "gender"),
        blood=v.choice(data.get("blood"), BLOOD, "blood group"),
        address=v.field(data.get("address"), "Address", 300),
        status=v.choice(data.get("status"), PATIENT_STATUS, "status"),
        phone_review=0,
    )


def level(patient, other):
    number = patient["phone"] == other["phone"]
    same_name = patient["name_key"] == other["name_key"]
    born = bool(patient["dob"]) and patient["dob"] == other["dob"]
    if number and same_name and born and patient["gender"] == other["gender"]:
        return 4
    if same_name and (number or born):
        return 3
    return 2 if number else 5


def review_required(db, values, old):
    my_id = old["id"] if old else None
    subject = (my_id, values["name_key"], values["dob"], values["gender"], values["phone"])
    matches = []
    rows = db.execute(
        """
        SELECT id,name,name_key,dob,gender,phone,registered,revision FROM patients
        WHERE (phone=? OR (name_key=? AND dob=?)) AND (? IS NULL OR id<>?)
        ORDER BY id
    """,
        (values["phone"], values["name_key"], values["dob"], my_id, my_id),
    )
    for row in rows:
        rank = level(values, row)
        if rank == 5:  # No meaningful match, so no confirmation is needed.
            continue
        # Reassess changed identifiers without repeating a shared contact warning.
        if old and (
            all(old[k] == values[k] for k in ("phone", "name_key", "gender", "dob"))
            or (rank == 2 and old["phone"] == values["phone"])
        ):
            continue
        matches.append(dict(row, level=rank))
    if matches:
        return DuplicateReview(subject, sorted(matches, key=lambda r: -r["level"]))


class Patients(Authorized):
    def save_patient(self, data, original=None, *, confirmed=None, reason="", explicit=None):
        """Return the committed ID or raise a validation or review exception."""
        if explicit is not None:
            explicit = v.field(explicit, "Patient ID", 100)
        with self.access("patients", True) as db:
            if explicit is not None:
                if not self.admin or original:
                    raise v.Invalid("Explicit IDs require administrator import access.")
                if db.execute("SELECT 1 FROM issued WHERE kind='patients' AND id=?", (explicit,)).fetchone():
                    from database import ID_ERROR

                    raise v.Invalid(ID_ERROR)
            values = demographics(data)
            old = check_version(db, "patients", original)
            review = review_required(db, values, old)
            if review:
                # Unwind the transaction before the caller displays a modal dialog.
                if review.ticket != confirmed:
                    raise review
                reason = v.field(reason, "Override reason", 240, required=review.level == 4)
            if not old:
                values.update(registered=now()[:10], registered_by=self.actor)
            code = store(db, "patients", values, old, explicit)
            action = "Updated patient" if old else "Registered patient"
            log(db, self.actor, action, code)
            if review:
                ids = ", ".join(r["id"] for r in review.rows)
                log(
                    db,
                    self.actor,
                    f"Duplicate override · {action}",
                    code,
                    f"Level {review.level} · {ids}" + (f" · {reason}" if reason else ""),
                )
        return code
