# Team responsibilities and presentation guide

Use this split to assign reviews and explain the system. Record only work each person actually completed. The source archive did not contain the team's GitHub history.

| Student | Suggested ownership | Live demonstration |
| --- | --- | --- |
| 1 | main.py, login.py, ui.py and the approved branding | Start KERGA, explain first-run setup, use Enter to sign in and lock the session |
| 2 | registration.py, patients.py and validation.py | Register an Ethiopic name, calculate age, cancel a duplicate and confirm a shared family number |
| 3 | records.py, patient_page.py and appointments.py | Filter patients, show history, choose an available doctor, and reject an overlapping appointment |
| 4 | database.py, migration.py, schema.sql, operations.py and clinic.py | Explain transactions and ID reservations, create a bill and demonstrate safe bulk deletion |
| 5 | auth.py, users.py, dashboard.py, reports.py, reporting.py and settings.py | Compare roles, run reports, export CSV, back up a database and explain test evidence |

## Working with GitHub

The local history starts with the unmodified supplied archive tagged `carepoint-baseline`. The Git bundle captures that baseline and the integration commits. The copy has no configured team remote. Clone the bundle to work with those commits or use a branch in the team's existing checkout to review the changes against its current head. Avoid replacing a newer branch or force-pushing unrelated histories.

Each member should work under their own account, describe their change in a commit, run the relevant tests and request review in a pull request. Link commits or reviews in the group submission. The included GitHub Actions workflow runs service checks on Windows and the full suite under a Linux virtual display. Keep credentials, database files, CSVs, backups, wheel caches and local settings out of source control.

## Five-minute walkthrough

1. Open a separate demo database. Compare dashboard totals with the patient list.
2. Enter a new patient who uses an existing phone. Show that cancellation preserves input, then check the contact and confirm a different individual. Repeat with all demographics matching to show the required reason. Do not invent an override in a real record.
3. Open the new patient and schedule a visit. Try a second visit with a partially overlapping start time. Show how changing the doctor alone still conflicts for the same patient.
4. In an administrator account, open a medical history, edit a demo payment and filter a report. Sign in as a receptionist and demonstrate the restricted navigation.
5. Show the results of the automated suite and point to the overlap query, the single age function and the migration snapshot. Use disposable, unlinked records for the deletion demonstration.

## Questions to rehearse

- **Why store a birth date?** Completed age changes at birthdays. A date gives a consistent result whenever a view is opened. An old numeric age cannot identify a birthday.
- **Why allow shared phones?** Several family members may share one contact. The patient ID is unique. The warning lets staff verify a legitimate shared contact.
- **Can two windows allocate the same ID?** Writers serialize before checking the counter and reserving the ID. A database constraint also enforces uniqueness.
- **What if a booking changes while being edited?** A revision check rejects the stale update. The user refreshes and reviews the changed data.
- **Can the UI alone enforce permissions?** A hidden menu improves usability. The service checks the current identity again in SQLite before protected work.
- **What is outside this assignment?** Direct file access bypasses application roles. A deployment with real health information would need further controls, review, support and recovery testing.
