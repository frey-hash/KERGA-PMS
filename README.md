# KERGA PMS 2.0

**Wolkite University · Software Engineering · Computer Programming with Python**

KERGA manages a fictional Ethiopian clinic. Staff can register patients, review possible duplicates, schedule appointments and record payments in birr. Administrators can also manage medical histories, review activity and export reports.

## Run on Windows

**The [app](app/) folder contains the complete application.** You can copy it on its own. Keep the files inside it together.

1. Install 64-bit Python 3.12 with the Python launcher, pip and Tcl/Tk. If you downloaded a ZIP, choose **Extract All** in File Explorer.
2. Open `app` and double-click **Start KERGA.cmd**. The first run creates a Python environment and installs the required packages. Allow internet access for setup. For an offline installation with Python 3.12 x64, place the matching Windows `wheels` folder next to the launcher first.
3. Create the first administrator with a unique password of at least 12 characters. Sign in and open the dashboard. There is no default password.
4. To add Desktop and Start menu shortcuts, run **Create KERGA Shortcuts.cmd** after placing the app in its permanent folder.

A fresh installation opens a separate demo database with 24 fictional patients and 6 doctors. In **Settings → Ethiopian demo data**, administrators can reset the examples or clear them after confirmation. A reset replaces edits to the demo records. Back up your work before continuing.

## Existing installations

Close KERGA and back up your old installation before upgrading. The previous `data/` folder stays in its original location. The new layout uses `app/data/`. To keep using your existing records, copy the closed data folder, including any SQLite sidecar files, into the new `app/` folder **before first launch**. Avoid overwriting another database. Recreate shortcuts after moving the application.

The demo uses `kerga-demo.db`. Standard records use `kerga.db` or the original `carepoint.db`. If both standard files exist, select a copy explicitly with `--database`. Verify the file path first because a new path starts an empty database. Older supported schemas receive a safety snapshot before migration. Check your records after upgrading and keep the original backup.

For classroom use only. SQLite storage is unencrypted. Use fictional records and keep databases, backups, credentials and exported reports out of Git.

## Source layout

| Location | Purpose |
| --- | --- |
| [app/src/main.py](app/src/main.py) | Opens the CustomTkinter window and manages sign-in, sessions and navigation. |
| [app/src](app/src/) | Python modules for forms, validation, patient records, billing and reporting. SQLite schema files live alongside the modules. |
| [app/assets](app/assets/) | Artwork, the Windows icon and the icon sheet. Each entry in `icons.json` gives the left, top, right and bottom edges of one icon in `icons.png`. |
| [app/requirements.txt](app/requirements.txt) | Python dependencies for the application and tests. |
| [tests](tests/) | Automated tests that use temporary databases. |

For example, `registration.py` collects form values. `patients.py` checks for possible matches using explicit rules, and `database.py` manages SQLite transactions. `ui.py` reads each icon from the shared image and selects the right colors for light and dark modes.

## Manual setup and tests

Use Python 3.11 or newer with Tk 8.6. On Linux or macOS, run these commands from the project root with a graphical display available.

```sh
python3 -m venv app/.venv
app/.venv/bin/python -m pip install -r app/requirements.txt
app/.venv/bin/python app/src/main.py
KERGA_RUN_GUI_TESTS=1 app/.venv/bin/python -m unittest discover -v
```

For Windows PowerShell, run these commands from the project root after the first successful launch.

```powershell
$env:KERGA_RUN_GUI_TESTS = "1"
.\app\.venv\Scripts\python.exe -m unittest discover -v
```

[GitHub Actions](.github/workflows/tests.yml) runs service tests on Windows and the full suite with a virtual display on Linux.

## From CarePoint to KERGA

CarePoint PMS was the starting project. The team renamed it KERGA and adopted the supplied KERGA design. Version 2 adds linked appointments, medical histories, payment tracking and a separate demo workspace. KERGA still recognizes older databases so existing records and patient IDs survive an upgrade. The [legacy schema](tests/legacy_schema.sql) contains only the old table definitions and index for migration tests.

## Credits and AI assistance

OpenAI Codex assisted substantially with the Python implementation, interface, database changes, automated tests and documentation. The sign-in screen uses an AI-generated reconstruction of the hospital image from the reference board.

The icon sheet preserves the original Lucide Static 1.91.0 raster images. See the [license and attribution](app/assets/LICENSE.txt).
