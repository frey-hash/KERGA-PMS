"""Application settings shared by the interface and business logic."""

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_DIR / "data" / "carepoint.db"
APP_NAME_PATH = PROJECT_DIR / "app_name.txt"
custom_name = APP_NAME_PATH.read_text(encoding="utf-8-sig") if APP_NAME_PATH.is_file() else ""
APP_NAME = " ".join(custom_name.split()) or "CarePoint PMS"

ADMIN = "admin"
RECEPTIONIST = "receptionist"
ROLE_LABELS = {ADMIN: "Administrator", RECEPTIONIST: "Receptionist"}
GENDERS = ("Male", "Female", "Other")
BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Unknown")
STATUSES = ("Active", "Inactive")
PASSWORD_ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 12

NAVY = "#123247"
NAVY_DARK = "#0C2536"
TEAL = "#0D9488"
TEAL_DARK = "#08756B"
BACKGROUND = "#EDF3F7"
WHITE = "#FFFFFF"
BLUE = "#2563EB"
RED = "#DC2626"
GRAY = "#64748B"
TEXT = "#17354A"
BORDER = "#DCE6EE"
