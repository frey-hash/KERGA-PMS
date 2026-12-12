"""Validate report date ranges and write administrator-authorized CSV exports."""

import csv
import os
import tempfile
from pathlib import Path

from operations import PATIENT_COLUMNS
from validation import ValidationError, validate_date_range


def csv_cell(value):
    """Keep text values that resemble formulas from executing in spreadsheets."""
    if isinstance(value, str):
        if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
    return value


class ReportService:
    def __init__(self, patients):
        self.patients = patients

    def statistics(self, start="", end=""):
        return self.patients.report(*validate_date_range(start, end))

    def export(self, destination, start="", end=""):
        rows = self.patients.export_rows(*validate_date_range(start, end))
        destination = Path(destination)
        if destination.resolve() == self.patients.database.path or destination.suffix.lower() != ".csv":
            raise ValidationError("Choose a .csv file for the export.")
        temporary_path = None
        try:
            # Place the temporary file beside the destination for an atomic rename.
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", newline="", dir=destination.parent, delete=False
            ) as handle:
                temporary_path = Path(handle.name)
                writer = csv.writer(handle)
                writer.writerow([heading for _, heading, _ in PATIENT_COLUMNS])
                writer.writerows([csv_cell(value) for value in row] for row in rows)
            os.replace(temporary_path, destination)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
        from database import log

        with self.patients.database.transaction(write=True) as db:
            user = self.patients.auth.require_user(db, admin_only=True)
            log(db, user.user_id, "Exported patient CSV", str(len(rows)))
        return len(rows)
