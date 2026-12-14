# KERGA architecture

## Control flow

`Application` owns the Tk event loop, the active identity and a single workspace. Initialization uses a worker for the database and plotting backend. Tk polls the worker with `after()`. All widget changes stay on the GUI thread.

| Component | Responsibility |
| --- | --- |
| main.py, login.py, ui.py, config.py | Startup, authentication views, shared styling, charts' colors, calendar, modal dialogs, sortable Treeviews and navigation |
| auth_artwork.py | Proportional photo cropping and resolution-aware drawing of the authentication screen decoration |
| auth.py, users.py | Original account service, enrollment, sign-in, session validation and administrator-controlled resets |
| validation.py, patients.py | Unicode normalization, dates, completed age, phone normalization, duplicate tickets and registration |
| operations.py, reporting.py | Original patient service interface, inclusive reports, SQL aggregation and atomic UTF-8 CSV export |
| clinic.py, appointments.py, encounters.py | Authorized operations, linked reads, exact amounts and booking conflicts |
| registration.py, records.py, patient_page.py | Forms, searchable selectors, record lists and patient history |
| dashboard.py, reports.py, settings.py | Counts, Matplotlib charts, export, device preferences and appointment duration |
| database.py, schema.sql, schema_v2.sql, migration.py, recovery.py | Connections, foreign keys, writer transactions, persistent ID reservation, schema and upgrades |

## Data model

```mermaid
erDiagram
    USERS ||--o{ PATIENTS : registers
    PATIENTS ||--o{ APPOINTMENTS : books
    DOCTORS ||--o{ APPOINTMENTS : attends
    PATIENTS ||--o{ MEDICAL : has
    DOCTORS ||--o{ MEDICAL : records
    PATIENTS ||--o{ BILLS : receives
    BILLS ||--o{ PAYMENTS : receives
    APPOINTMENTS o|--o{ MEDICAL : links
    APPOINTMENTS o|--o{ BILLS : links
    USERS ||--o{ LOGS : acts
```

The diagram represents logical links. SQLite enforces the staff registration link and the patient and doctor foreign keys. Audit actor IDs and creator IDs are retained as historical references. Actor 0 denotes a database upgrade. Each operation opens a connection, enables foreign keys and registers the shared age and case-folding functions. The patient reporting view calls the age function dynamically. External SQL tools need that function to query the view.

`counters` stores the highest suffix for each entity. `issued` permanently reserves committed IDs, including preserved legacy IDs. A writer takes `BEGIN IMMEDIATE`, checks role and record version, applies validation and saves the row and log together. On an exception SQLite rolls back. Staff use the original integer IDs.

## Authorization

| Action | Administrator | Receptionist |
| --- | --- | --- |
| Register and update patients | Yes | Yes |
| View patients and linked administrative history | Yes | Yes |
| Schedule, update, cancel and complete appointments | Yes | Yes |
| View doctors | Yes | Yes |
| Add or edit doctors | Yes | No |
| Read or edit medical records | Yes | No |
| Create bills, edit unpaid bills and add payments | Yes | Yes |
| View dashboard and registration summaries | Yes | Yes |
| Export patient CSV, view logs, manage staff or back up | Yes | No |
| Delete patient, doctor, appointment, medical or billing records | Yes | No |
| Change appearance and lock the session | Yes | Yes |
| Change booking duration, security timeout, restore or reset demo | Yes | No |

Staff deactivation preserves the original accounts and their historical references. Public administrator enrollment closes after setup. The account service uses PBKDF2-HMAC-SHA256, unique 32-byte salts, 600,000 iterations for new credentials and constant-time comparison. Existing hashes retain their recorded iteration counts. Five failed attempts on an account trigger a one-minute delay. Deactivation and password resets invalidate sessions. Authorization is checked inside service transactions and periodically during a session.

## Duplicate review

The phone index and a normalized name and date-of-birth index find candidate records. A shared number alone produces a contact warning. The same name with either birth date or number produces a potential duplicate. Agreement on name, phone, known birth date and gender requires a reason. The highest applicable warning is shown. Matching names alone are allowed. An unchanged shared number does not cause another contact-only prompt during editing.

A warning exception leaves the transaction before the dialog opens. The review ticket includes proposed identifiers and the IDs, versions and levels of matches. The next save recomputes all matches under a fresh writer reservation. A new or changed match triggers another review. Confirmed overrides record staff ID, operation, patient IDs, timestamp and any required reason. The warning lists demographics only.

## Scheduling and money

A booking occupies the local-time interval from its start up to, excluding, the end. Two active bookings overlap when each begins before the other ends. The query checks both doctor and patient, skips the current appointment, and excludes cancelled and other terminal statuses. Adjacent slots are allowed. Each appointment stores its original duration.

New bookings may be scheduled or confirmed. A scheduled booking can advance to confirmed, completed, cancelled or no-show. A confirmed booking can advance to a terminal status. Terminal records cannot be reopened or moved. The reason may still be corrected. Available doctors alone receive new or moved appointments.

ETB values are parsed with Decimal and stored as integer cents. Total must be positive. Paid must be between zero and total. The balance and payment status are derived on read. Each payment is a new row. A transaction updates the cached paid amount, its revision and the audit event. Cancellation is limited to unpaid bills and administrators. No refund or gateway is implemented.

## Additional modules

analytics.py chooses trusted GROUP BY expressions. reports.py draws the current selection and reporting.py guards file export. billing.py previews payments. filters.py applies optional record filters. samples.py seeds and resets isolated examples. team.py keeps the proposed presentation plan separate from users. recovery.py checks the schema and restores rows in dependency order.

The local audit history is useful for a classroom demonstration. Anyone able to modify SQLite files directly can change it. Administer folder permissions separately. There is no database encryption, external audit server or claim of medical suitability.
