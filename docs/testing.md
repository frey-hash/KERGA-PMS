# Verification guide

## Automated suite

Run from the project root in an environment with the dependencies installed.

| Check | Command |
| --- | --- |
| Business and database logic | `python -m unittest tests.test_system tests.test_clinic tests.test_expansion -v` |
| Full desktop suite in Windows PowerShell | `$env:KERGA_RUN_GUI_TESTS="1"` followed by `python -m unittest discover -v` |
| Full desktop suite in a graphical Linux session | `KERGA_RUN_GUI_TESTS=1 python -m unittest discover -v` |
| Optional static checks with Ruff installed | `ruff check` and `ruff format --check` |

Without the environment flag the GUI tests intentionally skip. A display is required. A virtual X11 display also works. Tests run in temporary directories. Service tests lower the PBKDF2 cost inside individual test fixtures for speed. The normal application uses the configured password cost. The interactive startup check also used that normal cost.

## Results during development

The supplied baseline passed its 27 service tests and both original desktop workflows before any source changes. KERGA adapts the original cases to generated IDs, birthday validation, review prompts and the expanded navigation. The version 2.0 suite has 86 service tests and 14 native GUI tests. The complete run passed on Linux with CPython 3.13, Tk 8.6, CustomTkinter 6.0, Pillow 13 and Matplotlib 3.11 on a 1440 × 900 virtual display. Separate visual checks used simulated 125% and 150% scaling. The release includes the verbose test log in `verification`.

| GUI workflow | Assertions |
| --- | --- |
| Administrator, registration and reports | Enrollment, Enter-key sign-in, missing values, searching, edits, deletion confirmation, live counts and CSV |
| Staff and resizing | All pages at 1020 × 625 and 1366 × 768, create and edit staff, receptionist access and restrictions |
| Linked records | Ethiopic patient name, doctor creation, patient preselection, appointment and linked history |
| Duplicate review | Cancel with input intact, confirm a shared number and inspect the audit record |
| Lock and appearance | Collapse and restore navigation, dark mode, lock and reauthentication, preference contents |
| Picker and billing | Real calendar interaction, searchable patient selection and exact payment balance |
| Setup and sign-in artwork | Image resolution, viewport sizing and form bounds after resizing |
| Text size | Three choices, navigation, table and form fonts, chart labels, saved preference after restart |

Additional GUI checks exercise the centered dialog and repeated click, registration rollback, automatic lock and credential reset, payment history and dark reports, demo reset with team swaps, and dashboard shortcuts.

Service tests include simultaneous registrations and bookings, review ticket invalidation, non-reusable IDs, invalid dates and phones, account revocation, migration of shared contacts, a legacy unique phone constraint, backup integrity and rejection of unknown schemas. A manual scripted smoke run additionally checks the real splash, a fresh administrator, fictional clinic data and live reporting.

## Windows and classroom checks

The Windows x64 Python 3.12 dependency cache was checked with pip's offline resolver. The Windows launch and shortcut files were reviewed on Linux. A Windows desktop run and a GitHub Actions execution were unavailable here.

1. Extract into a folder with spaces. With Python 3.12 x64 and Tcl/Tk installed, run the launcher without a network connection.
2. Create Desktop and Start menu shortcuts. Confirm the KERGA icon and working folder.
3. Sign in with the fictional database and check Ethiopic glyphs, dropdowns, keyboard focus, calendar selection, light and dark appearance, and the display scaling intended for the demonstration.
4. Try a high-confidence duplicate with an empty reason, inspect the existing patient, cancel and confirm that the form is intact. Use a disposable entry to verify the resulting audit row after a reason is supplied.
5. Try deleting a patient with a bill. Confirm that the entire selection survives. Back up the database and open a copy of the snapshot using `--database`.
