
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

