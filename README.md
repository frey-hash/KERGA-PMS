# KERGA — Patient Management System

**Rooted in culture. Built for care.**

A native Python desktop application for a university practical. KERGA uses CustomTkinter and ttk, SQLite, Pillow and Matplotlib. Use fictional data during demonstrations. The application operates locally, with no server, cloud account or online authentication.

![Dashboard with 24 fictional patients](docs/screens/dashboard.png)

## KERGA 2.0 for the classroom

The setup, sign-in and lock screens use a high-resolution hospital image with a curved border and a decorative footer that adapt to the window. The original KERGA logo is unchanged.

In **Settings → Text size**, choose **Compact** (14 px), **Standard** (16 px, the default) or **Large** (18 px). These are base text sizes before display scaling. Headings, form controls, tables, navigation and charts adjust together. The app remembers the choice on this device.

## First run and demo data

Extract to a **new folder**. On a clean installation, create your own administrator and sign in. KERGA loads an editable fictional Ethiopian clinic in `data/kerga-demo.db`. There are 24 patients, 6 doctors, 14 appointments, 6 visits, 6 bills and 4 payment events. The first dashboard should show 21 active patients. Dates are relative to setup or reset. The data is synthetic. Do not call sample numbers.

- In **Settings → Ethiopian demo data**, **Reset examples** replaces all demo records, including additions and edits, with new examples. **Clear demo** leaves it empty, even after restart. Both require administrator confirmation and first save a timestamped recovery file. Staff accounts, settings, team plan, audit entries and issued IDs remain. IDs continue increasing after reset.
- **Settings → Separate workspaces** switches between the demo and a separate standard file. You sign in independently. If a standard database already exists, normal startup chooses it. **Open demo** returns to your saved classroom data. When both standard filenames exist, startup requires an explicit choice. Never copy a standard file into the demo path.
- **Settings → Presentation team → Edit team** starts with Frezer, Guyo, Firaol, Anteneh and Million. Rename members or topics, or use Swap and Save team. This has no effect on staff permissions or actual authorship.
- Read the [ten-day course](docs/team-and-presentation.md) and [source companion](docs/source-guide.md). The full release also includes the printable handbook and verification log.

## Start on Windows

1. Extract the complete ZIP into a writable folder. Keep the files and subfolders together.
2. Install **64-bit Python 3.12 for Windows** with Tk, pip and the Python launcher. If Python is already installed, check it with `py -3.12 -m tkinter`.
3. Double-click **Start KERGA.cmd**. The launcher builds a local virtual environment. The downloadable release includes a `wheels` folder for an offline first installation with CPython 3.12 on Windows x64. Other Python versions or a source-only checkout may require internet during the first dependency installation.
4. On an empty database, create the first administrator with a unique password of at least 12 characters. Sign in, then use **User Management** to add receptionists. There is no default account or password bypass.
5. Optionally run **Create KERGA Shortcuts.cmd** for the current user's Desktop and Start menu. Leave the project in its final location so those shortcuts remain valid.

For an existing installation, **read [Upgrading a database](docs/upgrade.md) before launching**. Standard databases use `data/kerga.db` or the existing `data/carepoint.db`. No patient database ships with this release.

## Manual setup

Use Python 3.11 or newer with Tk 8.6 and a graphical display. Run the commands from the extracted project folder. On Windows use `.venv\Scripts\python.exe` in place of `.venv/bin/python`. Some Linux distributions package Tk separately as `python3-tk`. Install a system Ethiopic font, such as Noto Sans Ethiopic, for Ethiopic text.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

To install manually from the included cache on Windows x64 with Python 3.12, use `.venv\Scripts\python.exe -m pip install --no-index --find-links=wheels -r requirements.txt`.

## Demonstrate the clinic

Run the demo generator from the project root. It prompts for a new administrator and refuses an existing target or the default database. The two commands below use the virtual environment on Windows.

```bat
.venv\Scripts\python.exe -m tools.demo_data demo\kerga-demo.db
.venv\Scripts\python.exe main.py --database demo\kerga-demo.db
```

This optional command creates an independent copy of the same classroom dataset. Reopen the same file with the second command. The normal launcher uses the default database.

- Use **Register Patient** for new patients. Dates use the Gregorian calendar. The committed ID appears in the success message. The phone field accepts local and international forms.
- Open **Patient Records** and double-click a row to review the linked tabs. Use **Needs review** to find missing birth dates or legacy numbers that need correction. Use Ctrl or Shift for multiple selection. Administrators can delete a selection after confirmation. A linked record protects its patient or doctor from deletion.
- Add an available doctor before scheduling a visit. Use the search buttons to find a patient and a doctor. Times are local, in 24-hour format. Type a time or choose a suggested start. **Settings** changes the duration for future bookings.
- **Billing** uses ETB. Select a bill and use **Payment** to add an amount, method and date. **Receipt** shows individual entries. You can edit unpaid bills. A payment protects the bill from deletion or cancellation.
- **Reports** accepts optional inclusive dates with patient, doctor and appointment views. Visit and billing reports and CSV export require an administrator. **Activity Logs** records actions and duplicate overrides.
- Use the lock button or Ctrl+L before stepping away. Automatic lock defaults to five minutes. Locking clears the workspace and unsaved edits. The same account can unlock or another user can switch accounts. Remember username saves only the name, alongside the display mode and text size.
- **Settings** lets an administrator save a verified snapshot to a new file. Protect databases, backups and CSV files with operating-system permissions and encryption.

## Project materials

- [Architecture, data model and role matrix](docs/architecture.md)
- [Assignment coverage and artwork](docs/requirements.md)
- [Upgrade and rollback](docs/upgrade.md)
- [Tests and manual checks](docs/testing.md)
- [Team workflow and presentation](docs/team-and-presentation.md)

The release contains a local Git history bundle in `history/KERGA.bundle`. To get a development checkout, run `git clone history/KERGA.bundle KERGA-development` from the extracted folder. The package cache, test output and Git bundle are release extras. Use the source checkout for your team's GitHub repository.

This educational application has no clinical certification or encrypted database engine. Anyone with sufficient file access can read or change records outside the app. Do not use it with real clinical data without a separate security, privacy and operational review.
