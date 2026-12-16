"""Application settings shared by the interface and business logic."""

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
# Keep the historical path for an installation that already has records.
LEGACY_PATH = PROJECT_DIR / "data" / "carepoint.db"
DATABASE_PATH = LEGACY_PATH if LEGACY_PATH.exists() else PROJECT_DIR / "data" / "kerga.db"
APP_NAME = "KERGA PMS"

ADMIN = "admin"
RECEPTIONIST = "receptionist"
ROLE_LABELS = {ADMIN: "Administrator", RECEPTIONIST: "Receptionist"}
GENDERS = ("Male", "Female", "Other")
BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Unknown")
STATUSES = ("Active", "Inactive")
PASSWORD_ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 12


TITLE = "KERGA — Patient Management System"
SLOGAN = "Rooted in culture. Built for care."
ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
BLOOD = ("Unknown",) + BLOOD_GROUPS[:-1]
PATIENT_STATUS = STATUSES
AVAILABILITY = ("Available", "Unavailable", "On Leave")
APPOINTMENT_STATUS = ("Scheduled", "Confirmed", "Completed", "Cancelled", "No-show")
ACTIVE = APPOINTMENT_STATUS[:2]
PREFIX = dict(patients="KRG", doctors="DOC", appointments="APT", medical="MED", bills="BIL")
NAV = {
    "dashboard": ("Dashboard", "layout-dashboard"),
    "register": ("Register Patient", "user-round-plus"),
    "patients": ("Patient Records", "users"),
    "appointments": ("Appointments", "calendar-days"),
    "medical": ("Medical Records", "clipboard-plus"),
    "doctors": ("Doctors", "stethoscope"),
    "bills": ("Billing", "wallet"),
    "reports": ("Reports", "chart-no-axes-column"),
    "staff": ("User Management", "user-round-cog"),
    "logs": ("Activity Logs", "history"),
    "settings": ("Settings", "settings"),
}
RECEPTION_PAGES = {
    "dashboard",
    "register",
    "patients",
    "appointments",
    "doctors",
    "bills",
    "reports",
    "settings",
}
RECEPTION_WRITE = {"patients", "appointments", "bills"}

VERSION = "2.0"
TIMEOUTS = ("1", "5", "10", "15", "30")
SPECIALTIES = (
    "General Practice",
    "Internal Medicine",
    "Pediatrics",
    "Surgery",
    "Obstetrics and Gynecology",
    "Dermatology",
    "Cardiology",
    "Dentistry",
    "Ophthalmology",
    "Other",
)
SERVICES = (
    "Registration",
    "Consultation",
    "Laboratory Service",
    "Medical Procedure",
    "Medication",
    "Follow-up Visit",
    "Other",
)
METHODS = ("Cash", "Bank Transfer", "Mobile Payment", "Other")


def demo_path():
    return PROJECT_DIR / "data" / "kerga-demo.db"


def default_path():
    """Avoid silently choosing one database when two installations coexist."""
    current = PROJECT_DIR / "data" / "kerga.db"
    if LEGACY_PATH.exists() and current.exists():
        from validation import Invalid

        raise Invalid(
            "Both carepoint.db and kerga.db exist. Back up both, then run main.py --database with your chosen file."
        )
    if LEGACY_PATH.exists():
        return LEGACY_PATH
    return current if current.exists() else demo_path()
