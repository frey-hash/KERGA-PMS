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
DATABASE = DATABASE_PATH
BLOOD = ("Unknown",) + BLOOD_GROUPS[:-1]
PATIENT_STATUS = STATUSES
AVAILABILITY = ("Available", "Unavailable", "Inactive")
APPOINTMENT_STATUS = ("Scheduled", "Confirmed", "Completed", "Cancelled", "No-show")
ACTIVE = APPOINTMENT_STATUS[:2]
ROLES = ("Administrator", "Receptionist")
RECEPTION = RECEPTIONIST
PREFIX = dict(patients="KRG", doctors="DOC", appointments="APT", medical="MED", bills="BIL", staff="USR")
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
RECEPTION_PAGES = {"dashboard", "register", "patients", "appointments", "doctors", "bills", "reports", "settings"}
RECEPTION_WRITE = {"patients", "appointments", "bills"}
