# Team responsibilities and presentation guide

| Student | Ownership | Interfaces and dependencies | Local verification | Suggested branch |
| --- | --- | --- | --- | --- |
| 1 | Controller, login, navigation and shared styling | `main.py`, `login.py`, `ui.py`, `config.py`; coordinate the `AuthService` API with Student 5 and page constructors with all GUI owners. | First launch, Enter, session transitions, logout and window resizing. | `feature/controller-login` |
| 2 | Patient registration and validation | `registration.py`, patient rules in `validation.py`; form sends field dictionaries to Student 4's `PatientService`. | Required-field, age, phone, blood group and duplicate ID checks. | `feature/patient-registration` |
| 3 | Patient records, Treeview, search and filters | `records.py` uses `PatientService.search()` and the shared `DataTable`. Coordinate selected row IDs with Student 4. | ID, name and phone search, filters, scrollbar and selection checks. | `feature/patient-records` |
| 4 | Patient updates, atomic deletions and dashboard | `patient_page.py`, `dashboard.py`, `operations.py`; validate fields with Student 2 and use Student 5's authorization and transactions. | Original fields retained, selected IDs only, delete rollback and live metrics. | `feature/patient-operations-dashboard` |
| 5 | Database, password security, accounts and reporting | `database.py`, `auth.py`, `users.py`, `reporting.py`, `reports.py`; agree with Student 4 on aggregate and export queries. | Credential handling, role boundaries, staff changes, date filters and CSV. | `feature/data-auth-reporting` |

These are suggested assignments for the group. Substitute your own names and record the contributions that the team actually makes.

## Collaboration workflow

1. Agree on the interfaces in the table before editing shared modules. The form and records modules can be developed in parallel once the field keys, service calls and selection behaviour are agreed.
2. From a shared baseline, create the component branch with `git switch -c feature/<component>`. Keep fictional databases and credentials local. Each student can create their own first-run account.
3. Run the relevant temporary-database tests before requesting review. Have another student run the manual checks for the changed screen. Review module interfaces and assignments before merging.
4. Run the entire test suite after integration and rehearse on the same Windows laptop to be used in class.

## Code walkthrough for students

- Start with `Application` in `main.py`. The root and event loop stay alive while `navigate()` swaps the active frame. Follow the sign-in button to `AuthService.login()`, then back to the dashboard constructor.
- Follow `PatientForm._save()` in `registration.py`. It collects widget values in a dictionary. `PatientPage.save_patient()` chooses registration or update, and `validate_patient()` returns clean values for the SQL statement.
- In `records.py`, every Treeview item uses the patient ID as its item identifier. `tree.selection()` produces the exact IDs handed to editing and deletion. The select-all control takes the visible Treeview children, which are the filtered result.
- Open `database.py` alongside `operations.py`. The context manager handles commit, rollback and close while the service method names the operation and supplies its parameters.
- In `dashboard.py` and `reports.py`, each number comes from a SQL count. Registration, edits and deletes change what the next query returns. In `reporting.py`, the admin-authorized rows are written using the standard CSV writer.
- End in `tests/`. Each test uses a separate temporary database. Read the bulk-delete rollback test alongside the deletion code and the receptionist test alongside the role check.

## Potential lecturer questions

| Question | Suggested answer |
| --- | --- |
| Why use SQLite? | It persists data in one local file and provides constraints and transactions without running a separate database server. |
| Why use a Treeview alongside CustomTkinter? | CustomTkinter supplies the form and navigation widgets. ttk.Treeview provides column headings, scrolling and extended row selection. |
| How do you avoid duplicates when two windows register simultaneously? | The application normalizes the ID, and the database has a case-insensitive primary key. SQLite serializes writes and rejects a conflicting insertion. |
| What keeps a receptionist from calling delete directly? | The service resolves the signed-in account and requires an active administrator inside the deletion transaction. Hiding the button keeps the page appropriate for the role. |
| Why salt passwords? | Unique random salts give equal passwords different digests. PBKDF2 makes each offline password guess more expensive. |
| What happens when one row disappears before you delete a group? | The delete checks the number of affected rows. A mismatch raises an error and rolls back that transaction, including the rows already processed. |
| How are patient dates preserved during edits? | The UPDATE statement only sets editable fields. The selected ID locates the row and the original registration date and staff reference remain in place. |
| How do you show that the metrics are real? | Add a record, change its status, and reopen the dashboard. Show the SQL aggregation and its corresponding automated test. |
| What can someone with direct access to the database file do? | They can read or modify patient data outside the app. The assignment relies on host file permissions and uses fictional records. |
| How does the team use Git? | Each student works on an agreed component branch, runs its checks, requests review and merges through the team's shared repository workflow. |
