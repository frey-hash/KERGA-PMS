# KERGA PMS 2.0 — Patient Management System

**Wolkite University · Software Engineering · Computer Programming with Python**

*Rooted in culture. Built for care.*

KERGA is a desktop application for a fictional Ethiopian clinic. Staff can register patients, review possible duplicates, book appointments and record payments in Ethiopian birr. Administrators can also manage medical histories, review activity and export reports.

Python runs the application. CustomTkinter and ttk provide the interface, SQLite stores records locally, Pillow handles images and Matplotlib draws charts.

![KERGA dashboard showing 24 fictional patients](docs/screens/dashboard.png)

## Start on Windows

1. Install **64-bit Python 3.12** with the Python launcher, pip and Tcl/Tk. Run `py -3.12 -m tkinter` to check that Tk opens a window.
2. Choose **Code → Download ZIP** on GitHub, then **Extract All** in File Explorer. Alternatively, clone the repository with Git. Keep the project files together in a writable folder.
3. Double-click **Start KERGA.cmd**. On first use, the launcher creates a virtual environment and installs dependencies. The GitHub copy needs internet for this step. The app then works offline.
4. Create the first administrator with a unique password of at least 12 characters and sign in. There is no default password. Use **User Management** to add receptionists.
5. In **Settings**, choose a light or dark theme and adjust the text size. For optional Desktop and Start menu shortcuts, run **Create KERGA Shortcuts.cmd** from the final installation folder.

For an existing installation, read [Upgrading a database](docs/upgrade.md) before launching. Standard databases use `data/kerga.db` or the existing `data/carepoint.db`.

## Manual setup

Use Python 3.11 or newer with Tk 8.6 and a graphical display. To clone and run the project, start in a Linux or macOS terminal with Git installed. Some Linux distributions package Tk separately as `python3-tk`. Use a font such as Noto Sans Ethiopic for Ethiopic text.

```sh
git clone https://github.com/frey-hash/KERGA-PMS.git
cd KERGA-PMS
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

## Try the demo

On a fresh installation the **DEMO** workspace starts with 24 fictional patients, 6 doctors, 14 appointments, 6 visits, 6 bills and 4 payment events. The dashboard should show 21 active patients. Dates are relative to setup or reset. Use fictional data only and never call sample numbers.

- Use **Register Patient** for new patients. Dates use the Gregorian calendar. The committed ID appears in the success message. The phone field accepts local and international forms.
- Open **Patient Records** and double-click a row to review the linked tabs. Use **Needs review** to find missing birth dates or legacy numbers that need correction. Use Ctrl or Shift for multiple selection. Administrators can delete a selection after confirmation. A linked record protects its patient or doctor from deletion.
- Add an available doctor before scheduling a visit. Use the search buttons to find a patient and a doctor. Times are local, in 24-hour format. Type a time or choose a suggested start. **Settings** changes the duration for future bookings.
- **Billing** uses ETB. Select a bill and use **Payment** to add an amount, method and date. **Receipt** shows individual entries. You can edit unpaid bills. A payment protects the bill from deletion or cancellation.
- **Reports** accepts optional inclusive dates with patient, doctor and appointment views. Visit and billing reports and CSV export require an administrator. **Activity Logs** records actions and duplicate overrides.
- Use the lock button or Ctrl+L before stepping away. Automatic lock defaults to five minutes. Locking clears the workspace and unsaved edits. The same account can unlock or another user can switch accounts. Remember username saves only the name, alongside the display mode and text size.
- **Settings** lets an administrator save a verified snapshot to a new file. Protect databases, backups and CSV files with operating-system permissions and encryption.

### Keep demo data separate

- In **Settings → Ethiopian demo data**, **Reset examples** replaces all demo records, including additions and edits, with new examples. **Clear demo** leaves it empty, even after restart. Both require administrator confirmation and first save a timestamped recovery file. Staff accounts, settings, team plan, audit entries and issued IDs remain. IDs continue increasing after reset.
- **Settings → Separate workspaces** switches between the demo and a separate standard file. You sign in independently. If a standard database already exists, normal startup chooses it. **Open demo** returns to your saved classroom data. When both standard filenames exist, startup requires an explicit choice. Never copy a standard file into the demo path.

## Run the tests

Tests use temporary databases. On Windows, open PowerShell in the project folder after setup.

```powershell
$env:KERGA_RUN_GUI_TESTS = "1"
.\.venv\Scripts\python.exe -m unittest discover -v
```

On Linux with a graphical display, run `KERGA_RUN_GUI_TESTS=1 .venv/bin/python -m unittest discover -v`. Without this flag the desktop tests skip. The [GitHub Actions workflow](.github/workflows/tests.yml) runs service tests on Windows and the full suite on Linux with a virtual display.

## Team and documentation

Frezer, Guyo, Firaol, Anteneh and Million can exchange presentation topics under **Settings → Presentation team**. Each contributor should use their own GitHub account and link their change, test or review to the relevant issue or pull request.

- [Architecture, data model and role matrix](docs/architecture.md)
- [Assignment coverage and artwork](docs/requirements.md)
- [Upgrade and rollback](docs/upgrade.md)
- [Tests and manual checks](docs/testing.md)
- [Team workflow and presentation](docs/team-and-presentation.md)

## Data and privacy

Use this project for classroom exercises only. The SQLite file is unencrypted. Keep patient records, local databases, backups, CSV exports and passwords out of the repository.
