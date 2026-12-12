# Requirements and assignment traceability

## Functional requirements

| ID | Requirement | Implementation | Verification |
| --- | --- | --- | --- |
| F01 | Set up the initial administrator exactly once. Require a full name, unique username and matching passwords of at least 12 characters. | `login.py`, `auth.py`, `validation.py` | Service 01–02, GUI 01, manual M01 |
| F02 | Authenticate active accounts. Reject blank or incorrect credentials and inactive users. Support Enter, password visibility, role display and session cleanup at logout. | `main.py`, `login.py`, `auth.py` | Service 03–07, GUI 01–02, manual M02–M03 |
| F03 | Enforce administrator and receptionist access in the interface and service methods. Keep the last active administrator enabled. | `auth.py`, `main.py`, `operations.py`, `reporting.py` | Service 07, 09–10, 23, GUI 02, manual M03 and M11 |
| F04 | Register with patient ID, name, age, gender, phone and address required. Set blood group and status defaults and generate the date. Preserve phone numbers as text. | `registration.py`, `validation.py`, `operations.py` | Service 12–16, GUI 01, manual M04–M05 |
| F05 | List all nine patient columns. Search ID, case-insensitive partial name and phone. Combine gender and status filters. Show counts, no-match feedback, Show all and Refresh. | `records.py`, `ui.py`, `operations.py` | Service 17–18, GUI 01, manual M06–M07 |
| F06 | Load exactly one selected record and validate updates. Preserve ID, registration date and registering user. | `patient_page.py`, `registration.py`, `operations.py` | Service 10 and 19, GUI 01, manual M08 |
| F07 | Let administrators delete exactly the selected rows. Show name and ID for a single record and an exact count for multiple records. Honor cancel, warn on no selection and make bulk deletion atomic. | `patient_page.py`, `records.py`, `operations.py` | Service 20–23, GUI 01, manual M09 |
| F08 | Show real patient, gender, today and status counts, recent registrations and current user identity. Refresh on return to the dashboard. | `dashboard.py`, `operations.py`, `main.py` | Service 26, GUI 01, manual M10 |
| F09 | Show aggregate status, gender, age and daily registration reports. Apply inclusive dates and refresh. Allow administrators to save a CSV through Save As. | `reports.py`, `reporting.py`, `operations.py` | Service 10 and 27, GUI 01–02, manual M10–M11 |
| F10 | Create receptionist accounts, search the directory, update identity, reset passwords and activate or deactivate staff. Keep hashes out of the directory. | `users.py`, `auth.py` | Service 07–11, GUI 02, manual M11 |
| F11 | Automatically create a local database and preserve records across restarts. Supply an opt-in fictional generator for a separate database. | `config.py`, `database.py`, `tools/demo_data.py` | Service 24–25, manual M12 |

## Non-functional requirements

| ID | Requirement | Evidence |
| --- | --- | --- |
| N01 | Offline Windows desktop using Python 3, CustomTkinter, ttk.Treeview, Tkinter dialogs and SQLite. | `requirements.txt`, `README.md` and imports in the source |
| N02 | Use a single CTk root and mainloop. Organize Entry, ComboBox, button and frame widgets with grid, and include table scrollbars and meaningful form feedback. | `main.py`, `ui.py`, `registration.py`, `records.py`, manual M04–M09 and M12 |
| N03 | Use a light medical palette and resizable layout with a sidebar, header and scrollable forms. | `config.py`, `ui.py`, `main.py`, GUI 02 and manual M12 |
| N04 | Salt and hash passwords with PBKDF2-HMAC-SHA256 and compare digests with `hmac.compare_digest`. Use parameter binding, SQLite constraints, foreign keys and transactions. | `auth.py`, `database.py`, `operations.py`, service 01, 08, 14, 18, 22 and 25 |
| N05 | Use modular presentation, business and data layers and document the design for students. | [Architecture and diagrams](architecture.md) |
| N06 | Provide tests, manual verification, setup instructions, Git ignores, team ownership and presentation guidance. | `README.md`, `.gitignore`, [Testing](testing.md) and [Team and presentation](team-and-presentation.md) |

The project covers patient records and staff access. Appointments, billing, pharmacy, doctor management and diagnosis are outside its assignment scope.
