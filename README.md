# CarePoint PMS

CarePoint is an offline desktop Patient Management System for a five-student Software Engineering practical. It supports the patient records work handled by hospital administrators and receptionists. The project is intended for fictional demonstration data.

## Problem and objectives

Paper forms and separate spreadsheets make it hard to find patient records, spot duplicate identifiers and maintain consistent data. CarePoint keeps records in a single local SQLite database, validates them at entry and gives each staff role access to its permitted operations.

The practical demonstrates Python modules and classes, CustomTkinter and grid layout, Tkinter Treeviews and dialogs, parameterized SQL, transactional deletion, password hashing, automated testing and collaboration through component branches.

## Features and permissions

| Operation | Administrator | Receptionist |
| --- | --- | --- |
| Sign in, sign out and view dashboard | Yes | Yes |
| Register, search, view and edit patients | Yes | Yes |
| View aggregate reports and registration date filters | Yes | Yes |
| Delete individual or selected patient records | Yes | |
| Export patient records to CSV | Yes | |
| Create, search and manage staff accounts and reset passwords | Yes | |

The dashboard shows totals, registrations today, gender counts, active and inactive counts and recent registrations. Patient records support combined name, ID or phone search, gender and status filters, and horizontal and vertical scrolling. Reports show gender and age distributions and daily registrations. The CSV uses the report’s inclusive date range and exports all records when both dates are blank.

## System requirements

- Windows 10 or 11 with Python 3.11 or newer and the Python Tcl/Tk component. The commands below run in PowerShell.
- A laptop display around 1366 × 768 and write access to the project’s `data` directory.
- CustomTkinter 5.2.2 is the only direct external dependency. The app also uses Tkinter, ttk, SQLite, and Python’s standard-library modules for validation, security, dates and files.

### Install and launch on Windows

After installing Python, open the extracted project folder in File Explorer and double-click `Start CarePoint.cmd`. It creates the local environment, installs the required package if needed, and starts the app. On later runs, double-click the same file.

To open the project from your desktop, double-click `Create CarePoint Shortcuts.cmd` once from the same folder. Then double-click **CarePoint PMS** on your desktop or search for it in the Windows Start menu. Keep the project folder in one place so the shortcut can find it. If you move the folder, run the shortcut creator again from its new location.

To make a shortcut in File Explorer, right-click `Start CarePoint.cmd`, select **Show more options** if it appears, then choose **Send to → Desktop (create shortcut)**.

For manual setup, open the project folder in File Explorer, click the address bar, type `powershell` and press Enter. Run these commands one at a time.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Package installation requires internet access or a local wheel folder. To prepare for an offline installation, run `py -3 -m pip download -r requirements.txt -d wheels` on a connected machine, copy the wheel folder with the project and install with `.\.venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r requirements.txt`. After installation, CarePoint runs offline.

### Choose your team's application name

Open `app_name.txt` in Notepad or VS Code, replace its one line with a short name, and save. Close and reopen the app to apply the name to its window, sign-in page, and sidebar. Run `Create CarePoint Shortcuts.cmd` again to create shortcuts with the new name. The application still opens the same `data/carepoint.db`, so your accounts and patient records are available. The GitHub repository name can be chosen separately when you publish it.

### First launch

1. In **Set up CarePoint**, enter the owner’s full name and a username. Choose and confirm a unique password of at least 12 characters.
2. Select **Create administrator**, then sign in using the account you created.
3. In **User Accounts**, create a receptionist account for the role demonstration. Enter and confirm a separate password.
4. Each later launch opens sign-in and reads the existing database. Select **Log out** to return to sign-in during a session.

Usernames are case-insensitive and accept letters, numbers, dots, underscores and hyphens. Patient IDs are trimmed and stored in uppercase. Names and phone numbers can be shared across patients.

## Data storage and security

| Table | Contents |
| --- | --- |
| `users` | Staff identity, unique case-insensitive username, password hash, salt and iteration count, role, account status and creation date |
| `patients` | Unique case-insensitive patient ID, demographics, contact and address information, blood group, status, registration date and registering user ID |

The first launch creates `data/carepoint.db`. The path is resolved relative to the application folder. Each connection enables foreign-key checks, and `patients.registered_by` references `users.user_id`. CarePoint stores passwords as PBKDF2-HMAC-SHA256 digests using 600,000 iterations and a separate random salt for each password. Role and account checks run in the services, including for patient deletion, export and staff management.

SQLite patient and staff records are readable by anyone with direct file access. CarePoint relies on the operating system’s file permissions and lacks database encryption, a tamper-resistant audit trail and recovery controls. The assignment build is for educational use with fictional data. CSV files contain patient information in plain text. Formula-like text is prefixed with an apostrophe for spreadsheet safety. Use the spreadsheet’s text-import option for phone numbers to preserve leading zeros.

## Project layout

```text
carepoint-pms/
├── main.py, config.py, ui.py
├── app_name.txt
├── Start CarePoint.cmd, Create CarePoint Shortcuts.cmd
├── database.py, auth.py, validation.py, operations.py, reporting.py
├── login.py, dashboard.py, patient_page.py, registration.py, records.py
├── reports.py, users.py
├── tools/demo_data.py
├── assets/ and data/
├── docs/
│   ├── requirements.md
│   ├── architecture.md
│   ├── testing.md
│   └── team-and-presentation.md
├── tests/test_system.py, tests/test_gui.py
├── requirements.txt
└── .gitignore, .gitattributes
```

## Test the application

Run the service suite with temporary databases.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

To include the opt-in integration tests, run these commands from an interactive desktop session.

```powershell
$env:CAREPOINT_RUN_GUI_TESTS = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Follow the [manual GUI checklist](docs/testing.md#manual-windows-gui-checklist) to verify native dialogs, resizing and CSV export on the presentation laptop. [Requirements traceability](docs/requirements.md) maps the brief to source files and checks. The five team members can use the component boundaries and branch suggestions in [Team and presentation](docs/team-and-presentation.md).

## Edit and publish with GitHub Desktop

1. In VS Code, choose **File → Open Folder** and select the extracted `carepoint-pms` folder containing `main.py`. Edit the Python files there. Close and relaunch CarePoint to see saved changes.
2. In GitHub Desktop, choose **File → Add Local Repository** and select the same folder. If prompted, choose **Create a repository** in that folder. Check that the repository opens at the level containing `main.py` and `README.md`.
3. Review **Changes** before committing. The source, launcher, tests and documentation belong in the repository. `.gitignore` excludes the SQLite database, CSV exports, virtual environments, local shortcuts and credentials. Commit the project to the default branch.
4. Choose **Publish repository** and leave **Keep this code private** selected for a private team repository. Invite your teammates through the repository settings. Each teammate can clone it in GitHub Desktop, work on their own branch, and share changes through a pull request.

Each clone creates its own database on first launch. To retain your existing local data when adding the shortcut to an earlier release, copy only `Create CarePoint Shortcuts.cmd` into the folder you already use and run it there.

## Optional fictional demonstration database

The generator creates a new database at a path you choose and prompts for separate administrator credentials. The application itself opens an empty database on first launch.

```powershell
.\.venv\Scripts\python.exe -m tools.demo_data demo\carepoint.db
.\.venv\Scripts\python.exe main.py --database demo\carepoint.db
```

### Suggested live demonstration

1. Start with a fresh database and show the administrator setup and sign-in workflow.
2. Register a fictional patient. Try the same patient ID again and show the validation message.
3. Find the patient using a partial name or phone number. Edit the status, then show the updated dashboard.
4. Select multiple rows, cancel the delete prompt, then confirm deletion of only the intended fictional records.
5. Filter reports by date and export a CSV as administrator.
6. Create a receptionist. Sign in as that user, update a fictional patient and view the aggregate report.
7. Restart the application and show that the saved updates and remaining records persist.
