# KERGA PMS 2.0 | Ten-day Python lab

Wolkite University · Software Engineering · Second year · Computer Programming with Python

Use this as a proposed study plan. In Settings, scroll to Presentation team and choose Edit team. Change a name, edit a topic or swap responsibilities and save. The five guides below can travel with the topic. Only claim work a member actually completed. Keep the real issue, patch, test result and review for each contribution.

## Ten days to submission

Plan 60 to 90 minutes each day. Spend 15 minutes predicting the result, 35 minutes using the program, 15 minutes tracing code and the rest explaining it to a teammate. Start with the practical tasks here. Use the long source reference to find answers as you go.

- Day 1. Extract the full ZIP, run Start KERGA.cmd, create an administrator and sign in. Find 24 patients, 6 doctors and 14 bookings in the demo. Each member explains one dashboard card.
- Day 2. Follow main.py to LoginPage and DashboardPage. Trace one button to its callback. Swap roles and draw the path from memory.
- Day 3. Register one fictional patient. Test a blank field, an invalid date, a valid entry and a shared number. Explain when the ID becomes permanent.
- Day 4. Trace one patient through the schema. Search with both phone formats. Select two unlinked practice rows and cancel deletion before testing confirmed deletion.
- Day 5. Pick an available doctor. Book tomorrow at 16:00. Try 16:15 and 16:30 for that doctor with the default 30 minutes. Explain the different outcomes.
- Day 6. Record a fictional visit, inspect its history, create a bill and add two payments. Compare the receipt, dashboard and reports.
- Day 7. Create a receptionist. Compare menus and prove one service denial using the tests. Lock a session and practice a password reset.
- Day 8. Back up your demo. Edit one name, restart, reset the demo and restore a compatible copy. Run the full tests and save the results.
- Day 9. Choose a representative. Give each member two minutes to explain a different member's component. Fix any gap found in rehearsal.
- Day 10. Freeze the submission copy. Run offline on the presentation PC, check the screen scale and rehearse the six-minute demonstration. Keep a second copy of the ZIP.

## Core Python for everyone

Chapters 1 and 2 cover values and expressions. A phone starts as text so its first zero survives. A payment of 25.09 ETB becomes the integer 2509. A flag like cancelled controls a branch. Read a form with field.get() and separate text from numbers before doing arithmetic.

Chapter 3 covers functions. A parameter names an input. The argument is the actual value supplied. age(dob, today) returns completed years. The optional date makes a birthday test repeatable. A callback is a function saved for later. Passing command=self.save waits for a click. Writing self.save() runs it immediately.

Chapter 4 covers selection and iteration. In a duplicate check, an if chooses a warning. A for loop examines all candidates. A while loop can repeat the save after confirmation. A return exits the function. An exception travels to a handler when normal work cannot finish.

Chapter 5 covers strings. The form accepts 0912 345 678 and +251912345678. Both become +251912345678. Unicode normalization and casefold support comparisons while preserving the spelling displayed to the user. Phone numbers can be shared.

Chapter 6 covers collections. A list stores ordered rows, a tuple describes a column, a dictionary connects a field name to a value and a set answers permission questions. In self.fields["dob"].get(), the dictionary returns a widget and the widget returns its text.

A class defines how an object behaves. An object is one instance, such as an open patient form. Its __init__ method sets it up. The self parameter means this particular instance. self.fields is its instance variable. self.reset() calls a method on it. PatientForm inherits CTkFrame behavior. super().__init__ initializes that frame before KERGA adds inputs. The form also stores self.app, a reference to the main application.

## Frezer | Desktop and navigation

Trace main.py, login.py, ui.py and auth_artwork.py. Start at main(), which creates Application and enters mainloop(). The loop receives clicks and keyboard events. Application.start runs database setup off the GUI thread. The after callback polls for completion so the splash can update. ready builds services and show_login chooses setup or login. sign_in creates the authorized clinic. navigate destroys the previous page and grids the requested frame.

A CTkFrame groups widgets. A CTkLabel displays text or an image. CTkEntry accepts one line, CTkTextbox several, CTkComboBox a choice and CTkButton a callback. CTkProgressBar shows startup progress. CTkScrollableFrame protects smaller screens. A ttk.Treeview displays rows. grid puts widgets in numbered rows and columns. Weight gives a row or column spare room and sticky determines how an item fills it.

To explain the success dialog, open ui.Modal and ui.Success. CTkToplevel shares the root's event loop. transient links it to its owner. update_idletasks settles pending layout. geometry sets a clamped position computed from both window sizes. lift brings it forward. grab_set directs interaction into the dialog. focus_set requests keyboard focus. Done or Enter closes it. Escape also closes. grab_release frees interaction and destroy removes the window. wait_window is used for a decision that must return an answer.

Practice by clicking a dashboard card, changing text size and locking with a dialog open. Explain why closing a confirmation must leave its default answer false. The next member should identify the line that opens the success dialog only after saving.

## Guyo | Registration and validation

Trace registration.py, validation.py and patients.py. PatientForm.build loops over FIELDS to build a two-column form. The cell index is divided by two for the row. Its remainder selects the column. derive recalculates age after typing or a calendar choice. The display is read-only because the stored date is the source of truth.

Follow a click through PatientForm.save, submit, Patients.save_patient, database.store and the transaction commit. Then the form reads the saved record, resets and opens Success. A save in progress cannot start another save. A failed audit insert rolls the patient insert back and leaves the entered values on screen.

Test a date of 2000-02-29. On 2025-02-28 the age is 24. On 2025-03-01 it is 25. Unknown legacy birthdays remain unknown. Wrong dates, birthdays in the future and ages over 130 are rejected. Name, contact, address and gender must be valid. Unknown is a valid blood group.

An existing ID is rejected immediately. Shared phone only gives level 2. A name plus a shared number or birthday gives level 3. Matching name, phone, birthday and gender gives level 4 and requires an explanation. No relevant match is level 5. A review ticket records proposed identifiers and the matching record versions. Closing the dialog cancels the save. On approval the service checks again before committing.

Practice with two different fictional relatives using one phone. Cancel, verify that the form stayed filled, approve and inspect Activity Logs. Explain why a phone cannot be a database primary key.

## Firaol | Records and appointments

Trace records.py, filters.py, patient_page.py and appointments.py. A Treeview selection points into the current sorted row list. gridview.one() requires exactly one row. selected() supports multiple rows. A row number changes after sorting. Its business ID stays constant. Search clears old visible rows and repopulates only matches.

Double-click a patient. The linked tabs ask Clinic.rows for records with that ID. A selector shows names for people and stores IDs for SQLite. A receptionist cannot retrieve medical notes. The visit form can preselect a patient and verify that its doctor and optional appointment match the saved links.

Consider a 16:00 booking ending at 16:30. Overlap means old start is before new end AND old end is after new start. A 16:15 booking overlaps. A 16:30 booking can begin immediately. Scheduled and Confirmed reserve time. Completed, Cancelled and No-show release it. An edit excludes its own ID. A booking keeps the duration it had when created.

Set a doctor with a future booking to On Leave. The review explains how many appointments remain. Cancel the operation, then check that the booking still exists. Explain why changing availability must not silently move an appointment.

Practice an unlinked deletion and a mixed selection with a linked record. Predict which rows survive. In the mixed case the entire transaction rolls back.

## Anteneh | SQLite and recovery

Trace database.py, migration.py, clinic.py, operations.py and recovery.py. A primary key identifies one row. A foreign key requires an existing parent. JOIN brings names into a query result without saving duplicate names on each appointment. LEFT JOIN retains the main row when its optional staff information is missing.

Read this parameterized lookup. The question mark is a placeholder. The one-item tuple supplies its value. The trailing comma matters. SQLite treats the ID as data.

    row = db.execute("SELECT name FROM patients WHERE id=?", (code,)).fetchone()

BEGIN IMMEDIATE reserves the writer before reading the counter. issued remembers every committed code. counters remembers the largest suffix. Deleting KRG-000002 leaves its reservation. If the largest suffix is 24, the next new code is KRG-000025. A revision number stops two people saving conflicting edits.

An upgrade checks the source, makes a snapshot and preserves accounts, password digests, IDs and historical ages. The app never guesses a date of birth. A restore checks the version, structure, links, ledger and administrator. It makes another safety copy, deletes children before parents, inserts parents before children and advances credential versions.

Practice on the demo only. Back it up, change a name and restore. Explain why reversing the order of parent and child inserts would violate a foreign key. Describe how you would recover after a failed upgrade.

## Million | Authentication and reports

Trace auth.py, users.py, analytics.py, reporting.py, reports.py, dashboard.py and settings.py. A random salt gives separate accounts different digest inputs. PBKDF2 repeats a password-based calculation. At login the service calculates a candidate with the saved salt and iteration count, then compares digests with hmac.compare_digest. Passwords cannot be recovered from a reset button. The administrator assigns a replacement.

Read the version check as a short sequence. The number is illustrative.

    Sign in         stored version 4    session (user 7, version 4)
    Reset password  stored version 5    earlier session still holds 4
    Check access    4 differs from 5    discard session and sign in again

The interface checks periodically. The service checks again before protected work. Automatic lock compares elapsed monotonic time to the idle limit. A dashboard clock update is not a user action. A locked session cannot reopen under a changed version.

Use the Reports menu. COUNT counts rows. GROUP BY makes one result per date, service or status. SUM adds money in minor units. Charges use billing dates. Receipts use payment dates. CSV exports require administrator access and protect spreadsheet cells that could be interpreted as formulas.

Practice by comparing a receptionist's menu with the administrator's. Explain why a hidden menu button alone cannot secure a patient record. Demonstrate one dashboard filter, one report and an authorization test.

## Shared lab | Visits, money and demo reset

Read encounters.py, billing.py, samples.py and team.py together. A medical encounter needs a patient, doctor, nonfuture visit date, symptoms, diagnosis, treatment and medication entry. The operator chooses Not Prescribed explicitly when appropriate. These fields store human-entered information. Use only fictional examples.

The fresh examples total 1,800.00 ETB in non-cancelled charges, 1,100.00 ETB in receipts and 700.00 ETB outstanding. Select a 350.00 ETB bill with 100.00 ETB paid. Record another 50.00 ETB. The remaining balance is 200.00 ETB and the receipt has two events. Pay the remaining balance and inspect the status. Attempt an overpayment and explain the rejection.

The classroom reset checks a database marker and administrator access. It saves a verified safety copy, clears dependent demonstration records and inserts new examples only for Reset. Clear leaves the demo empty. Both preserve accounts, settings, team plan, audit entries and ID reservations. A regular database cannot be reset this way.

Exercise for all five members. Use Settings to exchange two responsibilities, restart, verify that the plan is saved and explain why the account permissions did not change. Then trace one test from tests/test_expansion.py with a partner.

## Live demonstration and submission

Minute 1. Sign in, point to the fictional data notice and read one dashboard value. Minute 2. Trigger validation, register a patient, read the confirmation and search for the ID. Minute 3. Show the patient overview, schedule a booking and try an overlap. Minute 4. Show a fictional visit and record a partial payment. Minute 5. Open the receipt, compare a report and show the audit entry. Minute 6. Show a receptionist limitation, demonstrate lock and explain the safety backup.

For an offline Windows rehearsal, open PowerShell inside the extracted project after the launcher has installed dependencies. The environment flag enables the desktop tests. These commands use temporary test databases.

    $env:KERGA_RUN_GUI_TESTS="1"
    .venv\Scripts\python.exe -m unittest discover -v

If a module import fails, check that you extracted the entire 2.0 archive into a separate folder. In particular, dashboard.py imports pixels from the matching ui.py. A ZIP opened in the browser is not an extracted working directory.

Keep the main README, requirements, program files, assets, both SQL scripts, tests and documentation together. Never commit real records, backups, personal credentials, exports or virtual environments. Assign a reviewer to every student change. Do not invent Git authors, commit dates or contributions. One representative presents and all five should be ready to explain a transaction.

Use the function and SQL reference after this guide. Search for the module name, then go to its line number in the editor. If you edit the source later, use the function name because line numbers will move.
