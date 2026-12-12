# Test cases, results and manual verification

The service suite uses `unittest` and creates a temporary `carepoint.db` for each test. The optional GUI suite creates its own temporary database and opens the native application. It substitutes deterministic responses for message boxes and Save As so workflows can be repeated without user input.

## Automated results

**27 service tests and 2 native Tk integration tests passed** with Python 3.12, CustomTkinter 5.2.2 and a 1366 × 768 virtual Linux desktop. Screens were also visually inspected. Separate checks used the native confirmation dialog to cancel a bulk deletion and the native Save As dialog to create and verify a CSV. A native Windows run is pending.

| ID | Case | Expected and observed result |
| --- | --- | --- |
| 01 | Initial administrator setup and a second setup attempt | First setup succeeds. The password is salted and hashed with the configured iterations. Repeat setup is denied. |
| 02 | Short password and mismatched confirmation | Both are rejected. First-time setup remains available. |
| 03 | Successful case-insensitive login and logout | Correct account resolves and service access ends at logout. |
| 04 | Incorrect password | Authentication fails. |
| 05 | Unknown username | Authentication fails. |
| 06 | Empty credentials | Blank and whitespace-only credentials are rejected. |
| 07 | Disable staff after sign-in, then reactivate | Existing session is denied and inactive account cannot sign in. Reactivation permits sign-in. |
| 08 | Duplicate username with different letter case | Account creation is rejected. |
| 09 | Deactivate the last active administrator | Change is rejected and the administrator remains active. |
| 10 | Receptionist permissions | Patient registration, editing and reports work. Staff operations and CSV export are denied. |
| 11 | Administrator updates and resets a staff account | Search finds the new details. Only the new password succeeds. |
| 12 | Valid registration | ID and name are normalized, age zero works, date is generated and staff ID is saved. |
| 13 | Blank required fields | All six individually tested blanks are rejected. |
| 14 | Duplicate patient ID and shared patient details | Duplicate ID is rejected. Distinct IDs with matching name and phone both save. |
| 15 | Invalid age and valid age 130 | Negative, decimal, excessive and nonnumeric ages fail. Age 130 saves. |
| 16 | Invalid and formatted Ethiopian phones | Invalid numbers fail. A formatted international number saves as text. |
| 17 | Search by ID, name or phone and combine gender and status filters | ID and case-insensitive partial name find the expected row. Local and international queries find both phone representations. Filtered results meet all selected criteria. |
| 18 | No matches and literal search punctuation | Missing search text and SQL-like strings return zero rows. |
| 19 | Update an existing patient | Editable fields change. ID, original date and registering user are retained. |
| 20 | Single delete | The selected row is removed and an unselected row remains. |
| 21 | Multiple delete | Both selected rows are removed. Other rows remain. |
| 22 | Bulk delete with one missing row | The entire deletion rolls back. |
| 23 | Receptionist tries deletion | Permission is denied and the row remains. |
| 24 | Reopen database | Setup stays complete and records persist. |
| 25 | Invalid registering-user foreign key | SQLite rejects the write on a fresh connection. |
| 26 | Dashboard statistics after register, edit and delete | Totals, date and gender counts, status counts and recent ordering reflect the saved records. |
| 27 | Date filters, age groups and administrator CSV export | Inclusive dates filter both summaries and daily rows. Age groups and CSV contents match the result, and formula-like text is escaped. |
| GUI 01 | Administrator workflow | Setup, Enter, show password, registration, no matches, filtering, read-only edit ID, selection guard, cancellation, successful bulk deletion, dashboard and CSV all work through GUI callbacks. |
| GUI 02 | Staff and resizing workflow | Account creation and edit, logout, receptionist access restrictions and report access work. All pages fit at the minimum tested size and both reporting tables retain visible rows. |

## Manual Windows GUI checklist

Work in a new demonstration database and use fictional information. To exercise first-time setup without touching the default database, launch with `--database verification\carepoint.db` in an empty verification folder.

| ID | What to do | Expected result |
| --- | --- | --- |
| M01 | Open the fresh database. Try a short password and a mismatched confirmation, then create the owner account with valid details. | Warnings explain both errors. Successful setup leads to sign-in. Restarting keeps setup complete. |
| M02 | Submit a blank sign-in, enter incorrect credentials, toggle **Show password**, then use Enter with the valid administrator credentials. | Invalid sign-ins are refused, the password display toggles, and Enter opens the dashboard with the user's name, date and role. |
| M03 | Visit each administrator page, then log out. Repeat after signing in as the receptionist. | Login returns after logout. The receptionist can reach Dashboard, Manage Patients and Reports. User Accounts, Delete selected and Export CSV are absent. |
| M04 | Use **Register** with required fields missing. Complete the form using gender, blood group and status dropdowns. Check the date and use **Clear**. | Missing fields are rejected. Every dropdown works, the date is generated and the defaults return on Clear. |
| M05 | Register a fictional patient with a leading-zero Ethiopian phone. Reuse the same ID with different capitalization. Try an invalid age and phone. | Registration succeeds with a message and clears the form. The table updates. Duplicate ID and invalid values are rejected. |
| M06 | Search by ID, by mixed-case partial name and by both local and international forms of the phone. Combine a gender and status filter. Search for a missing name. | Matching records and displayed counts agree. The missing search displays a no-match dialog. |
| M07 | Scroll the patient table horizontally and vertically. Use Show all and Refresh. Select individual rows and use Ctrl and Shift selection. As admin, filter and use Select all and Clear selection. | All columns are reachable. Show all clears search and filters. Select all targets only rows in the filtered table. |
| M08 | Try Edit selected with zero or multiple rows selected. Edit one row and inspect the patient ID and registration date. Change its status, then try to save after selecting another row before reselecting the original. | The form loads only one row. Original ID and date stay read-only. Saving needs the patient being edited to be the sole selection. A successful save updates the table. |
| M09 | Use Delete selected with no rows, then select one row and cancel the confirmation. Select several and cancel, then retry with Yes. | No selection is warned about. The single prompt identifies the person, the multiple prompt gives the exact count and cancellation preserves data. Only selected rows are removed after Yes. |
| M10 | Reopen the dashboard after edits and deletions. In Reports apply a same-day range, a range with no matches and an invalid range. Clear dates and refresh. | Dashboard and report counts reflect saved data. Date bounds are inclusive. Empty results and invalid ranges produce appropriate feedback. |
| M11 | As administrator, save a CSV through Save As and inspect the output. Create, search for, rename, reset and deactivate a receptionist account. Try signing in while inactive, then reactivate it and sign in with the reset password. Try deactivating the last administrator. | CSV rows match the report date filter. Staff changes take effect, inactive sign-in fails, and the last active administrator remains enabled. |
| M12 | Resize on a 1366 × 768 Windows display and check sidebar, header, tables and both forms. Close and reopen the app. | Navigation and form actions are reachable, and scrollbars reveal additional rows, columns or fields. Remaining records and staff accounts persist. |
