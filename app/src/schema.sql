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

CREATE TABLE IF NOT EXISTS counters (
    kind TEXT PRIMARY KEY, last INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS issued (
    kind TEXT NOT NULL, id TEXT NOT NULL COLLATE NOCASE, PRIMARY KEY(kind, id)
);
CREATE TABLE IF NOT EXISTS patients (
    id TEXT PRIMARY KEY COLLATE NOCASE, name TEXT NOT NULL, name_key TEXT NOT NULL, dob TEXT,
    gender TEXT NOT NULL, phone TEXT NOT NULL, phone_review INTEGER DEFAULT 0,
    address TEXT NOT NULL, blood TEXT NOT NULL, status TEXT NOT NULL,
    registered TEXT NOT NULL, registered_by INTEGER REFERENCES users(user_id), legacy_age TEXT,
    revision INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS patients_registration_date ON patients(registered);
CREATE INDEX IF NOT EXISTS patient_phone ON patients(phone);
CREATE INDEX IF NOT EXISTS patient_name_dob ON patients(name_key, dob);
CREATE TABLE IF NOT EXISTS doctors (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, specialty TEXT NOT NULL,
    phone TEXT NOT NULL, availability TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS appointments (
    id TEXT PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id),
    doctor_id TEXT NOT NULL REFERENCES doctors(id), starts TEXT NOT NULL,
    minutes INTEGER NOT NULL CHECK(minutes BETWEEN 5 AND 180),
    status TEXT NOT NULL CHECK(status IN ('Scheduled','Confirmed','Completed','Cancelled','No-show')),
    reason TEXT NOT NULL, created_by TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS doctor_calendar ON appointments(doctor_id, starts);
CREATE INDEX IF NOT EXISTS patient_calendar ON appointments(patient_id, starts);
CREATE TABLE IF NOT EXISTS medical (
    id TEXT PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id),
    doctor_id TEXT NOT NULL REFERENCES doctors(id), visit TEXT NOT NULL, diagnosis TEXT NOT NULL,
    treatment TEXT NOT NULL, notes TEXT NOT NULL, created_by TEXT NOT NULL,
    created TEXT NOT NULL, updated TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS medical_history ON medical(patient_id, visit);
CREATE TABLE IF NOT EXISTS bills (
    id TEXT PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id), service TEXT NOT NULL,
    billed TEXT NOT NULL, total INTEGER NOT NULL CHECK(total>0),
    paid INTEGER NOT NULL CHECK(paid BETWEEN 0 AND total),
    created_by TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS bill_history ON bills(patient_id, billed);
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, actor INTEGER NOT NULL, action TEXT NOT NULL,
    target TEXT NOT NULL, detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT OR IGNORE INTO settings VALUES ('slot_minutes','30');
PRAGMA user_version = 1;
CREATE VIEW patient_report AS SELECT id patient_id,name full_name,dob,
    age_years(dob) age,gender,phone,address,blood blood_group,status,
    registered registered_date,rowid sequence FROM patients;
