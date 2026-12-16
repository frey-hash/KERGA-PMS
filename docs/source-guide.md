# KERGA 2.0 source companion

Use Ctrl+F to locate a file or method. L indicates its first line. Open the matching file in the unmodified source ZIP and press Ctrl+G in your editor. For each method, follow the inputs, the change it makes and the value returned. The SQL notes below each module explain its database calls. Tests use temporary files.

## Frezer · desktop and interaction

### main.py

The entry point and owner of one desktop session. Follow it first when you want to know which screen appears next.

- L62  `Application`  Application extends CTk, so the app itself is the root window. It holds services, the current user, the outer screen and the page inside it.
- L65  `Application.__init__`  Read kerga.local beside the chosen database, fall back to safe display settings, scale to the screen, clear old image caches, create timers and choose splash or direct startup.
- L129  `Application.start`  Advance the splash and submit one slow job to a worker. Tk continues processing messages while the job runs.
- L133  `Application.start.load`  Create Database and import the plotting canvas in the worker. Return the database object. Widget creation stays on the main thread.
- L142  `Application.start.poll`  Inspect the Future every 40 ms. On failure show a message and close. On success finish the bar and schedule ready.
- L156  `Application.ready`  Store Database, build AuthService, PatientService and ReportService, then ask for the first appropriate login screen.
- L164  `Application.switch_workspace`  Confirm administrator access, open the separate file and return to its own login or initial setup.
- L182  `Application.show_login`  Remove the prior page and choose initial setup, sign-in or a locked username.
- L191  `Application.create_admin`  Send four setup values to AuthService. Show input errors inline or rebuild the login page with the new username ready.
- L206  `Application.sign_in`  On unlock, check the saved ID and credential version before and after login. Load the inactivity policy, build the workspace and open the dashboard.
- L230  `Application.shutdown`  Try to log a sign-out, clear authentication on a database error, then destroy the root.
- L238  `Application.activity`  A real mouse or keyboard event records monotonic time. The clock on the dashboard never resets this timer.
- L242  `Application.lock`  Pass the current username to logout. This lets KERGA require the same account to unlock.
- L247  `Application.invalidate`  Remove protected windows and show the reason the user must sign in again.
- L251  `Application.logout`  Destroy open child dialogs, log out, clear the user and clinic references, and show the lock or login screen.
- L277  `Application.success`  Open a Success window for a signed-in user. Keep its reference so a repeat click can be ignored.
- L282  `Application.save_preferences`  Serialize only theme, username and text_size to JSON. A failed file write raises a visible notice.
- L291  `Application.resize_text`  Ignore a repeated size. Otherwise set the shared font size, save the preference and queue a rebuild after the current event.
- L298  `Application.rebuild_settings`  While Settings remains active, restyle the table, rebuild the workspace and return to Settings so existing widgets receive new fonts.
- L304  `Application.theme`  Save Light, Dark or System and rebuild the current page using the selected colors.
- L311  `Application._build_workspace`  Create the sidebar, profile and clock, replaceable content area and footer. Grid weights give spare space to the main content.
- L364  `Application.build_sidebar`  Build only allowed destinations from NAV. A scrollable menu fits small screens. A collapsed sidebar keeps the icons.
- L397  `Application.build_sidebar.go`  Remember the current key in a default argument, then navigate when that particular button is pressed.
- L436  `Application.collapse`  Flip the compact flag, rebuild just the sidebar and restore the selected appearance.
- L442  `Application.highlight`  Recolor the active navigation button and its icon so the visible page is clear.
- L451  `Application.refresh_identity`  Recheck the account, shorten a long display name and update the time.
- L457  `Application.clock`  Use a shorter local date and time format when space is limited or text is large.
- L465  `Application.wrap_description`  Recalculate the description width when layout changes. Only update it if the value differs.
- L470  `Application.verify_session`  Check the active account every 12 seconds. Log out on revoked access and reschedule even after a temporary SQLite error.
- L484  `Application.tick`  Check elapsed idle seconds once a second. Lock at the threshold, otherwise refresh the clock.
- L492  `Application.navigate`  Recheck identity and access, replace the old page, set its title and build a dedicated page or the shared Records list.
- L517  `Application.refresh`  Reload the displayed identity and ask the page to refresh when it supplies that method.
- L522  `Application.notify`  Replace an older banner with a short message. A timer removes this particular banner after 3.6 seconds.
- L539  `Application.report_callback_exception`  Catch exceptions that escape Tk callbacks. Handle access, validation, OS and SQLite failures visibly. Record unexpected problems for testing and pass them to Tk.
- L556  `main`  Parse --database, create the root and run mainloop. The module guard invokes this only when launched as a program.

### login.py

Builds the branded opening, administrator setup, login and locked-session screens. The authentication service decides whether credentials work.

- L27  `identity`  Combine the approved logo with separate text labels. A white tile helps the mark stand out in dark mode.
- L43  `Splash`  A frame shown while real initialization work happens.
- L44  `Splash.__init__`  Arrange the logo, slogan, progress bar, status label, stethoscope and resizable wave. Begin at a small progress value.
- L70  `Splash.stage`  Replace the caption and set the progress fraction supplied by Application.
- L75  `LoginPage`  A single form class with three modes. Setup adds name and confirmation. Lock fixes the username. Normal login offers Remember username.
- L76  `LoginPage.__init__`  Create the artwork layer, form, named fields, inline messages and submit button. Choose keyboard focus after the widgets exist.
- L159  `LoginPage.request_art`  Cancel a pending redraw. Draw once when idle, then wait 55 ms after later resize events so a drag does less work.
- L167  `LoginPage.draw_art`  Calculate visible pixels and clearance, skip duplicate sizes, create a scaled CTkImage and center the form in the remaining area.
- L184  `LoginPage.destroy`  Cancel an outstanding drawing timer before destroying its widgets.
- L189  `LoginPage._field`  Group label, icon and entry. Highlight the border on focus, bind Enter to submit, and add an eye button for secrets.
- L206  `LoginPage._field.toggle`  Switch the entry between masked and visible text, then swap eye icons. The string itself stays the same.
- L219  `LoginPage.update_strength`  Show a live length hint. At least 16 characters with 9 distinct characters earns the stronger hint. The service applies the actual password rule.
- L232  `LoginPage._submit`  Read entry values and call create_admin or sign_in. Returning break stops further handling of the same key event.

### ui.py

Shared widget factories, colors, fonts, reusable windows and the table class. Most screens import these helpers instead of repeating style code.

- L32  `loaded_image`  Read an image inside a file context and return an in-memory RGBA copy with transparency.
- L37  `dark`  Ask CustomTkinter which appearance is active and return a Boolean.
- L41  `color`  Resolve a light/dark pair to a single color for libraries such as Matplotlib. Leave a single color unchanged.
- L49  `set_text_size`  Set the module-wide text preference. Invalid input falls back to Standard.
- L55  `pixels`  Translate a design size into logical pixels. The base 13 becomes 14, 16 or 18. Tiny labels gain at most two pixels.
- L63  `font`  Build a CTkFont with the platform face, scaled size and selected weight.
- L68  `art`  Cache an image by name and display size so repeated views can reuse it.
- L77  `icon`  Select paired light and dark icon files, fall back to white for absent navigation variants and cache the CTkImage.
- L89  `frame`  Make a CTkFrame container with the requested fill, outline and radius.
- L93  `label`  Create a CTkLabel for text or an image. Apply the shared font and default left alignment.
- L105  `button`  Choose colors and icon tint from the button kind. Pass the callable as command and return a styled CTkButton.
- L137  `entry`  Return a single-line CTkEntry with hint text and a readable font. A caller can pass show to mask a password.
- L153  `combo`  Make a read-only choice list unless editable is true. Set a default and pass the chosen value to the callback.
- L178  `Modal`  A CTkToplevel dialog that temporarily receives input for its owner.
- L179  `Modal.__init__`  Record the parent and previous grab, fit and position the window, connect Escape and the close button, then queue show.
- L211  `Modal.show`  Reveal the dialog, bring it forward and take the input grab and keyboard focus.
- L225  `Modal.focus_if_active`  Return keyboard focus only if this is still the active dialog.
- L229  `Modal.close`  Release the grab, destroy this window and restore the previous modal window if it still exists.
- L238  `confirm`  Start with False, wait for a decision while Tk still handles events, and return the result. Closing or cancelling leaves False.
- L249  `confirm.accept`  Mark the answer True before closing the confirmation window.
- L259  `calendar_picker`  Use the current entry date or today. Build month and year choices, previous and next buttons, a day grid and Today.
- L270  `calendar_picker.select`  Replace the text with an ISO date and emit <<Picked>> so a calculated field can refresh even without typing.
- L276  `calendar_picker.render`  Rebuild weekday headings and day buttons for the chosen month. Capture each date in its own callback.
- L296  `calendar_picker.move`  Convert year and month to a month index, offset it, then use divmod to cross year boundaries within the offered range.
- L318  `style_tree`  Configure ttk Treeview row colors, height, selection and headings using the current font and screen scale.
- L356  `Grid`  A CTkFrame around ttk.Treeview with two scrollbars, sorting, row selection and an empty-state label.
- L359  `Grid.__init__`  Set visible columns, choose single or multiple selection, attach header commands and bind double-click and Enter when a row opener exists.
- L383  `Grid.__init__.show`  Update a scrollbar from the visible fractions. Hide it when all rows or columns already fit.
- L400  `Grid.sort`  Change the sort key or reverse the current direction and rebuild the visible rows.
- L405  `Grid.fill`  Copy and optionally sort the records, display alternating row colors and use a list index as each temporary tree ID.
- L410  `Grid.fill.value`  Sort numbers numerically and fall back to case-folded text. The leading 0 or 1 keeps different data types comparable.
- L428  `Grid.selected`  Convert selected tree IDs into complete dictionaries from the current sorted list.
- L431  `Grid.one`  Enforce exactly one selected row for actions such as Edit. Otherwise raise a validation error.
- L438  `Success`  A reusable window for acknowledging committed work. It inherits positioning, Escape and grab handling from Modal.
- L441  `Success.__init__`  Place the logo and check icon above the confirmation. Read the saved ID, name, status and date when a patient is supplied. Bind Enter and Done to close.

### auth_artwork.py

Pillow draws the background at the display resolution. The login form and its controls are real widgets placed above this image.

- L18  `clinic_photo`  Cache the high-resolution clinic picture as RGB to avoid reopening it on each resize.
- L23  `_gradient`  Make a grayscale ramp and map the ends to two specified colors.
- L28  `_border`  Draw the curved boundary at three times its final size, then reduce it for a smooth edge.
- L39  `_diamonds`  Repeat lines in nested diamond and cross shapes to form the corner pattern.
- L59  `footer`  Layer colored waves and corner patterns on a transparent canvas. Render large and shrink to reduce jagged edges.
- L87  `backdrop`  Crop the photo proportionally, combine masks and a gradient edge, then place the footer within the clearance left by the form.

## Guyo · registration and validation

### registration.py

A single form builds different inputs from FIELDS for patients, doctors, appointments, medical records and bills.

- L99  `choose`  Load patients, doctors or appointments and return the selected row through a callback.
- L111  `choose.select`  Pass exactly one row to the supplied callback and close the selector.
- L119  `choose.refresh`  Filter the loaded rows with matches as the user types. Distinguish an empty list from an unsuccessful search.
- L133  `duplicate_dialog`  Show candidate identities in a modal, with warning text determined by the highest level. Wait for cancellation or confirmation.
- L155  `duplicate_dialog.view`  Open a read-only demographic overview for the selected match.
- L176  `duplicate_dialog.proceed`  Require a nonblank reason at level 4. Return the review ticket and trimmed reason to the waiting form.
- L193  `PatientForm`  This reusable editor keeps widgets in fields and foreign keys in links. An original record distinguishes edits from new saves.
- L194  `PatientForm.__init__`  Assemble title, scrollable body, feedback and action buttons. Copy original values and optionally preselect a patient.
- L239  `PatientForm.reset`  Remove old field widgets, clear linked choices and rebuild from the starting values. Editing restores the original values.
- L246  `PatientForm.build`  Use row i // 2 and column i % 2. Build a selector, dropdown, entry, calculated label or multiline box according to each key.
- L288  `PatientForm.build.none_prescribed`  Write the explicit no-medication phrase only after the operator requests it. Confirm replacement of existing notes.
- L326  `PatientForm.link`  Store a related ID separately from its label. Display names and IDs from the linked table.
- L331  `PatientForm.link.selected`  Store the ID in links but show the readable name and related details. This avoids confusing people with similar names.
- L344  `PatientForm.link.pick_record`  Open a selector, limiting appointment choices to the selected patient if available.
- L348  `PatientForm.link.clear_link`  Remove an optional link without modifying the appointment itself.
- L366  `PatientForm.derive`  Recalculate age and balance after typing or picking a date. While input is incomplete, display a hint rather than interrupting typing.
- L384  `PatientForm.save`  Guard against repeated clicks. Disable Save during the operation and re-enable it if the form survives.
- L398  `PatientForm.submit`  Read values, choose the bound method from a dictionary and retry reviews when approved. Reset only on success. Show the patient saved in SQLite.
- L457  `edit_dialog`  Put a PatientForm in a Modal and supply its finish callback. The same form can now create or edit linked records.
- L462  `edit_dialog.finish`  Close the editor and refresh either the caller's detail view or the current application page.

### patients.py

Owns demographic checks, duplicate decisions, confirmation tickets and the final patient write.

- L11  `Review`  A frozen dataclass, meaning a small record whose fields cannot be reassigned. It holds the proposed identity and a snapshot of candidate matches.
- L16  `DuplicateReview`  A validation exception carrying the candidates. Raising it signals that the user needs a decision before saving.
- L17  `DuplicateReview.__init__`  Choose the highest warning level and build a ticket from the proposal and each matching ID, revision and level.
- L24  `demographics`  Require a valid birthday, clean the name and phone, validate the menu choices, limit address to 300 characters and clear the phone-review flag.
- L41  `level`  Return 4 for all four fields matching, 3 for name plus number or known birthday, 2 for a shared number, or 5 for no warning. ID conflicts are rejected separately.
- L52  `review_required`  Select candidates other than the edited row, skip unchanged identifiers and repeated contact-only warnings, sort by severity and prepare a review if needed.
- L56  `SQL`  Find candidates by phone OR by normalized name together with date of birth. Bind the current ID twice to include all on creation and exclude self on editing. Order by ID for stable comparisons.
- L79  `Patients`  A group of patient methods inherited by Clinic. Its parent Authorized supplies transaction and permission handling.
- L80  `Patients.save_patient`  Check explicit import IDs, validate, check the revision, compare a fresh review ticket, write the patient and audit entries, then return the stable ID.
- L88  `SQL`  Test whether an explicitly imported code already appears in issued, including IDs of deleted patients.

### validation.py

Small reusable input rules. Most functions return a cleaned value or raise Invalid, which is another name for ValidationError.

- L11  `ValidationError`  A ValueError subclass with messages intended for people filling out the forms.
- L15  `required`  Convert None to an empty string, trim the ends and reject blank input with a field-specific message.
- L22  `normalize_patient_id`  Require a nonblank identifier and uppercase it for consistent lookups.
- L26  `normalize_username`  Require a username and use casefold for case-insensitive comparison.
- L30  `validate_account`  Require a staff display name. The normalized username must contain 1 to 40 ASCII lowercase letters, digits, dots, underscores or hyphens.
- L38  `validate_password`  Require a nonblank password of at least 12 characters and an exact match with confirmation. Return normally on success.
- L45  `compact_phone`  Strip whitespace, dots, parentheses and hyphens from a search term. This accepts partial searches.
- L49  `validate_date_range`  Accept optional endpoints. Check that real calendar dates round-trip to YYYY-MM-DD, reject reversed dates and return two strings or None values.
- L70  `clean`  Normalize Unicode to NFC and turn any run of whitespace into one space. This also flattens line breaks.
- L74  `key`  Clean and case-fold a comparison key while retaining the original spelling separately for display.
- L78  `field`  Check cleaned text for presence when required, a maximum length of 160 by default and no null character.
- L87  `person`  Require a letter. Permit Unicode letters and marks, spaces, a period, straight or curly apostrophes, a hyphen and the Ethiopic word separator.
- L96  `choice`  Accept only a member of the supplied list or tuple. Otherwise report which choice is invalid.
- L102  `phone`  Remove spaces, parentheses and hyphens. Require 0 or +251, then nine allowed digits. Return the canonical +251 form. See the registration lesson for prefixes.
- L110  `iso`  Parse a Gregorian date, check the exact zero-padded format and return a date object. Impossible dates raise Invalid.
- L121  `age`  Return Unknown for missing legacy dates. Reject future dates and ages above 130. Subtract one when the birthday is still ahead.
- L134  `slot`  Combine a checked date with exactly HH:MM in 24-hour time. This returns a local datetime.
- L141  `cents`  Require 1 to 10 digits, optionally followed by a dot and 1 or 2 digits. Decimal converts ETB to integer cents without binary rounding.
- L148  `money`  Format nonnegative integer cents as birr and two digits after the point. For 5 cents the display is 0.05.
- L152  `ActionReview`  A recoverable warning used for doctor changes and similar visits.
- L155  `ActionReview.__init__`  Preserve the message and a ticket describing the proposed change and affected rows.
- L160  `narrative`  Check a clinical field for blank input and length while keeping line breaks. Return at most 2,000 characters.

## Firaol · records and scheduling

### records.py

A common list screen for patients, doctors, bookings, medical records, bills, staff and logs. COLUMNS supplies field keys, labels and widths. FILTERS supplies optional choices.

- L107  `Records`  Each instance represents one table and keeps a reference to the signed-in Clinic service.
- L108  `Records.__init__`  Build the search box, filters, refresh control, Grid, count and role-dependent action buttons. Connect typing, Return, selection changes and Ctrl+A.
- L194  `Records.payment`  Pass one selected bill to the payment window with a callback to reload the list.
- L199  `Records.receipt`  Supply the selected bill ID to a preview that loads the balance and payment events.
- L204  `Records.cancel_bill`  Require confirmation. An authorized service rejects cancellation if money has been received.
- L217  `Records.show_all`  Clear the search box and return each filter to its first option, then reload the data.
- L224  `Records.refresh`  Fetch a fresh list through Clinic.rows, translate staff role codes into readable labels, then filter it.
- L231  `Records.filter`  Apply the filter function to each loaded dictionary. Show a helpful empty message and update the selection counter.
- L235  `Records.filter.include`  Check gender, special choices such as Today and Needs review, or an ordinary status or availability. Then test the search text through matches.
- L265  `Records.count`  Read how many rows are visible and how many are selected and update the label.
- L270  `Records.select_all`  Select all currently displayed tree children. Return break to prevent a second handler taking over.
- L274  `Records.clear_selection`  Remove the current selection while keeping the records visible.
- L277  `Records.add`  Route new patients to the registration page, new staff to the staff dialog and other new entries to the reusable editor.
- L287  `Records.view`  Get one selected row. Patients open their linked history. Other records open a field-by-field summary.
- L295  `Records.edit`  Pass one record to the staff editor or to the shared form as its original snapshot.
- L305  `Records.transition`  For a live booking, ask for confirmation, save a copy with the requested status, refresh the table and show a banner.
- L319  `Records.delete`  Reject an empty selection, describe a single row or count, ask before permanent deletion, then call Clinic.delete and reload.

### filters.py

Additional field and date filters shared by record tables.

- L22  `accepts`  Test name or ID fragments and inclusive date limits. A false result removes the row from the visible list.
- L40  `open_filters`  Build the additional fields appropriate to this module and remember existing selections.
- L51  `open_filters.apply`  Read nonblank filters, reject reversed dates and update the visible rows before closing.

### patient_page.py

Displays one record in a modal window. Patient details connect demographics to related appointments, medical history and billing.

- L11  `info`  Arrange field labels and values in a scrollable two-column grid. Show Unknown instead of a blank value.
- L30  `record_view`  Build a read-only view from COLUMNS plus link and creation details for related rows. A linked row can open its patient's overview.
- L70  `details`  Create the patient header, badge, tabs and allowed action buttons. Restrict a read-only dialog to Overview.
- L108  `details.load`  Reload the patient by code and rebuild allowed tabs. Each related table is filtered by the same patient ID.
- L127  `details.load.open_row`  Use the table and tab captured when the callback was created to open the selected child record.
- L138  `details.refresh`  Reload both the detail dialog and its parent screen after a successful edit.
- L156  `details.action`  Launch the appropriate editor. Pass the original patient for Edit, or pass the patient ID to prefill a new linked record.
- L163  `details.back`  Close the detail window. When appropriate, navigate back to the patient list.

### appointments.py

Gives Clinic its doctor and appointment methods. TRANSITIONS specifies the next states. The interval comparison prevents two active visits using one resource simultaneously.

- L18  `check_conflicts`  Compute the proposed end, then check stored starts and ends against the proposed interval. Report the first shared doctor or patient that overlaps.
- L21  `SQL`  Restrict active rows to another ID, a shared doctor or patient, an old start before the proposed end, and an old end after the proposed start. SQLite builds the end using the saved minutes.
- L35  `Calendar`  A set of booking and doctor methods using the same access checks as Patients. This is different from the date picker.
- L36  `Calendar.save_doctor`  Check contact and availability, compare other doctors and request review for similar names, numbers or affected bookings. A new record gets today's date and staff ID.
- L52  `SQL`  Read every other doctor in a stable order so the operator reviews a consistent set.
- L64  `SQL`  List upcoming scheduled or confirmed bookings with their versions. Changes invalidate the review.
- L87  `Calendar.duration`  Read the default slot length from settings and turn the stored text into an integer.
- L89  `SQL`  Read slot_minutes for display. The stored value is text, converted to int.
- L91  `Calendar.change_duration`  Require a digit string or integer representing 5 through 180 minutes. Change the shared default and log it in one write transaction.
- L95  `SQL`  Set the shared duration by name. Existing appointment rows are untouched.
- L98  `Calendar.save_appointment`  Check the version, patient, doctor, time, allowed status, duration and optional reason. Enforce scheduling rules, store the visit and record an audit event.
- L110  `SQL`  Read the duration again in the new booking's transaction. Edits keep the original duration.
- L128  `SQL`  UNION ALL looks for either a linked visit or a bill before allowing a booking to change participants.

## Anteneh · database and recovery

### database.py

Centralizes SQLite connection setup, permission checks, record lookup, identifier allocation, version checks and common writes.

- L15  `now`  Return the local date and time as text to second precision. Several modules use its first ten characters as a date.
- L19  `log`  Add an audit row using the caller's open connection so the log follows that transaction.
- L40  `SQL`  Insert the action, time, actor, affected record, description, module and outcome in the current transaction.
- L46  `get`  Accept only known business tables. Look up a primary key, return a dictionary or raise a useful missing-record error.
- L49  `SQL`  Fetch one • Only a table from PREFIX can be used. The bound value is its ID. fetchone returns a row or None.
- L55  `allocate`  Reserve a generated or explicit code in issued. Advance the matching numeric counter without decreasing it, even for imports.
- L57  `SQL`  Initialize counter • Insert a kind if absent. Existing counter values stay unchanged.
- L58  `SQL`  Read counter • Fetch the high-water mark for this kind. The surrounding write transaction already reserves the writer.
- L61  `SQL`  Reserve ID • Insert the kind and code. A duplicate key raises IntegrityError and prevents reuse.
- L66  `SQL`  Advance safely • max(last, suffix) prevents a lower imported suffix from moving the counter backwards.
- L70  `store`  Build placeholders from service-controlled dictionary keys. Insert with a fresh ID or update by existing ID and increment revision.
- L77  `SQL`  Edit • Set the approved fields using bound values and add one to revision for that ID. check_version already ran inside the same write transaction.
- L84  `SQL`  Add • Use dictionary keys for trusted columns. Bind ID first, then values in the same order as those keys.
- L88  `check_version`  Return None for a new record. For edits, reload the saved row and reject a stale revision before any overwrite.
- L97  `Database`  Represents a database file and how to use it. Each operation gets its own connection.
- L100  `Database.__init__`  Resolve the file location and immediately ensure its schema is ready.
- L108  `Database.initialize`  Create the parent directory if needed and call the migration function inside a write transaction.
- L113  `SQL`  Check whether the file has any existing database objects before creating a demo marker.
- L116  `SQL`  Mark only a fresh classroom workspace for seeding at setup.
- L118  `SQL`  Read the persistent demo marker. Choosing a file by its name alone cannot turn its records into disposable examples.
- L126  `Database.transaction`  Open SQLite with a five-second lock timeout, enable row names and foreign keys, register two functions, begin, yield and finally close. The connection context commits or rolls back.
- L131  `SQL`  Enforce links • Foreign-key checks must be enabled on every new SQLite connection.
- L137  `SQL`  Begin • BEGIN opens a deferred transaction. BEGIN IMMEDIATE reserves writing before checks, so a second writer waits or times out.
- L144  `SessionExpired`  A specialized validation error that tells the GUI to end an invalid session instead of offering another field edit.
- L148  `Authorized`  Shared base for patient, calendar, visit, reporting and recovery methods. The same account rules apply in every group.
- L149  `Authorized.__init__`  Store the database and authentication service. Take a snapshot of the current user for later comparisons.
- L155  `Authorized.admin`  A property returning whether the stored role is administrator. Read it as clinic.admin with no parentheses.
- L159  `Authorized.actor`  A property giving the signed-in staff ID used by audit logs.
- L162  `Authorized.allowed`  Choose the receptionist read or write set. The administrator passes this page-level check automatically.
- L166  `Authorized.access`  Recheck the active account inside the transaction. Compare ID and role, enforce permissions and convert foreign-key failures to a readable warning.

### migration.py

Prepares a fresh database or converts the specific two-table CarePoint layout. The order of its steps protects the original records.

- L12  `initialize`  Inspect version, integrity and table names. For the known older schema, check patient columns, copy and verify a backup, rebuild, convert rows and verify counts and links.
- L13  `SQL`  Read the schema version number. Zero can mean an empty file or the earlier application.
- L16  `SQL`  Collect table names from SQLite metadata while excluding its internal tables. Compare to known layouts.
- L18  `SQL`  Run quick_check before conversion. Stop when the result differs from ok.
- L34  `SQL`  Confirm the user security columns are present without reading any rows.
- L35  `SQL`  Check stored payment fields, including the opening amount flag.
- L36  `SQL`  Ensure visits support clinical fields and the optional appointment.
- L37  `SQL`  Check the doctor registration fields.
- L38  `SQL`  Check the bill cancellation and appointment fields.
- L39  `SQL`  Check the activity module and outcome fields.
- L47  `SQL`  Count patients before the upgrade to detect omissions.
- L57  `SQL`  Reserve existing business IDs, ignoring reservations already present.
- L58  `SQL`  Read every reservation for the current kind, including deleted records.
- L62  `SQL`  Insert the largest suffix or retain a higher existing counter.
- L70  `SQL`  Compare the number inserted against the new patient count. A mismatch raises an exception.
- L77  `credentials`  Return ordered credential tuples to compare before and after the upgrade. Never print these values.
- L80  `SQL`  Fetch credentials in stable user order so equality detects any changes.
- L86  `verify`  Check integrity, broken links and ledger totals before accepting a copy.
- L88  `SQL`  Check the SQLite file for structural problems.
- L89  `SQL`  Return each broken parent link. Any row is a failure.
- L92  `SQL`  Compare paid with the sum of individual payments for each bill. An empty sum counts as zero.
- L97  `snapshot`  Create a new file and return its path after a consistent SQLite copy and integrity check.
- L102  `SQL`  Use the SQLite backup API from a separate reader while other writers are excluded.
- L103  `SQL`  Check the safety copy before making changes.
- L108  `run_sql`  Apply the project's fixed SQL statements within one transaction. These particular scripts contain no embedded statement delimiters.
- L112  `SQL`  Execute one statement from a project SQL file.
- L115  `install_base`  Build schema version 1, optionally converting the original numeric ages and reserving historical IDs.
- L129  `SQL`  Read the original patient column names.
- L131  `SQL`  Keep the old patient table temporarily until the copy is complete.
- L132  `SQL`  Release the earlier date index name.
- L135  `SQL`  Add version, failure count and retry deadline with initial values of zero.
- L138  `SQL`  Read each old patient in insertion order. Retain the old age and leave birthday unknown.
- L159  `SQL`  Compare the number of copied rows with the number read.
- L161  `SQL`  Remove the temporary table only after the count matches. Rollback can still reverse this.

### clinic.py

One interface for five groups of operations. READS contains fixed SELECT and JOIN templates for each record list.

- L28  `display_data`  Translate a row for display. Derive age and review flags, split appointment date and time, or format bill amounts, balance and status.
- L57  `matches`  Normalize a search term, try matching phone digits in local and international forms, then search readable values. Ignore internal revision and legacy flags.
- L77  `Clinic`  Combines registration, scheduling and additional operations. The common Authorized base stores one authenticated identity.
- L80  `Clinic.logout`  Log the sign-out in a write transaction before clearing the in-memory authentication state.
- L85  `Clinic.rows`  Select a trusted query, optionally bind a patient ID on a supported linked table, sort, check access and prepare dictionaries for the GUI.
- L97  `SQL`  Execute one of the seven READS templates. Optional patient filtering binds one ID. ORDER sorts starts ascending or visit and billing dates descending.
- L99  `Clinic.find`  Wrap a trusted table query, look up one ID case-insensitively and return a display row. Detect deleted records.
- L102  `SQL`  Treat the selected query as a subquery and look up a single returned id using COLLATE NOCASE. The original list sorting is removed.
- L107  `Clinic.delete`  Limit deletion to business tables and administrators. Check each selected revision before deleting and logging all items within a single transaction.
- L116  `SQL`  Remove the current version-checked row by ID. All selected deletions and their audit entries share one transaction.

### recovery.py

Copy only verified rows from a compatible SQLite backup. Never run its schema.

- L28  `structure`  List schema objects in a stable order so an unexpected table or trigger causes rejection.
- L31  `SQL`  Compare SQL definitions of all application objects. Ignore SQLite's own internal tables.
- L35  `validate_source`  Hold the source read transaction open. Verify the structure, ledger, administrator credential format and settings before replacement.
- L37  `SQL`  Prevent the incoming schema from using untrusted functions in database definitions.
- L38  `SQL`  Start a stable read of the backup.
- L39  `SQL`  Require version 2 so the ordered columns match.
- L42  `SQL`  Check active administrators for usable credential fields. The backup owner still needs the password.
- L56  `SQL`  Read duration and timeout from the incoming settings.
- L67  `Recovery`  A group of authorized settings, snapshot and recovery operations inherited by Clinic.
- L68  `Recovery.timeout`  Read the shared lock policy and return minutes as an integer.
- L70  `SQL`  Look up the lock duration.
- L72  `Recovery.set_timeout`  Accept one of five permitted values. Save and audit the change for an administrator.
- L75  `SQL`  Save one validated duration using a bound value.
- L78  `Recovery.backup`  Exclusively create the destination, copy with SQLite and verify it. Log success only after verification.
- L87  `SQL`  Copy the reserved database through SQLite's snapshot API.
- L94  `Recovery.restore`  Require explicit approval and the current administrator password. Make a safety copy, replace rows atomically, invalidate old sessions and return the safety path.
- L107  `SQL`  Remember the highest session version before replacement.
- L109  `SQL`  Clear child tables first. All deletions are still reversible until commit.
- L111  `SQL`  Iterate source rows in their original order.
- L113  `SQL`  Insert rows using one placeholder per column. Start with parent tables.
- L115  `SQL`  Raise each credential version beyond both its restored value and the previous maximum.

### operations.py

PatientService provides an alternate field vocabulary for callers and performs patient queries used by the dashboard, reports and CSV export.

- L26  `PatientService`  A service that combines the existing account checks with patient-specific operations. The GUI registration form calls Clinic directly.
- L29  `PatientService.__init__`  Keep database and auth references. Construction can happen before sign-in because individual operations check the session.
- L33  `PatientService.clinic`  Construct a Clinic for the currently authenticated account.
- L36  `PatientService.register`  Translate full_name and blood_group into name and blood. Set defaults, normalize any explicit ID and delegate to save_patient with any approval.
- L46  `PatientService.search`  Validate optional filters, bind the search term in SQL and return dictionaries ordered newest registration first.
- L61  `SQL`  Search the reporting view. instr returns a positive position for a substring. casefold handles case. CASE and substr try the other phone format. Optional gender and status narrow results. Newer registrations come first.
- L78  `PatientService.get`  Normalize an ID, fetch one patient from the reporting view and handle a missing row.
- L81  `SQL`  Read one normalized patient ID from patient_report. PATIENT_FIELDS turns missing age into the word Unknown.
- L89  `PatientService.update`  Load the current patient by normalized ID, translate the incoming fields and pass that row as the original to save_patient.
- L100  `PatientService.delete`  Admin only. Remove repeated IDs, delete in a batch, compare affected and requested counts and log each deletion. A missing ID rolls back the batch.
- L106  `SQL`  Repeat one parameterized DELETE for each distinct ID. A count mismatch raises an error and undoes the batch.
- L119  `PatientService.dashboard`  Read the summary and at most seven recent registrations within the same transaction.
- L123  `SQL`  Recent list • Sort registration day and then sequence descending. LIMIT 7 affects this list only.
- L129  `PatientService.report`  For the chosen interval, return a summary dictionary and one count per registration date.
- L133  `SQL`  Daily report • An omitted bound disables that side of the filter. Include both endpoints, group by registration day and count rows, newest day first.
- L143  `PatientService._statistics`  Count all matching rows and conditional gender, status, today and age groups. Return one dictionary, including zero counts when empty.
- L144  `SQL`  Summary • COUNT(*) counts every selected patient. Each COUNT(CASE WHEN ... THEN 1 END) ignores nonmatching NULLs. Age bands include an explicit missing group.
- L165  `PatientService.export_rows`  Check administrator permission and retrieve the export fields in the same order as the CSV headings.
- L168  `SQL`  Export • Return all authorized rows in the inclusive period, ordered like the recent list without its seven-row limit.

## Million · accounts and reports

### auth.py

Enrolls the administrator, verifies credentials, manages staff and checks whether a stored login is still valid.

- L19  `AuthenticationError`  A ValueError used when a sign-in attempt fails.
- L23  `AccessDenied`  A PermissionError used for missing active accounts or denied administrator operations.
- L28  `User`  An immutable public account record. It contains ID, name, username, role, status and creation date. Credentials are excluded.
- L37  `password_digest`  Feed the UTF-8 password, salt and saved iteration count into PBKDF2 using HMAC-SHA256. The result is bytes.
- L41  `password_record`  Generate a fresh 32-byte salt and return the digest and salt in hexadecimal plus the iteration count.
- L47  `AuthService`  Stores the current user's ID and account version. It consults SQLite again before protected work.
- L50  `AuthService.__init__`  Start with a database reference and an empty session.
- L55  `AuthService.needs_setup`  Ask whether an administrator exists. No administrator means the first-run form is needed.
- L57  `SQL`  Check whether any admin exists to decide if enrollment should appear. SELECT 1 only tests existence.
- L59  `AuthService.setup_admin`  Validate the inputs, prepare credentials, check for an administrator again under the write lock, insert the account and log setup.
- L64  `SQL`  Repeat that test inside a reserved write transaction so two setup windows cannot both create a first administrator.
- L74  `AuthService.login`  Clear any old session, check input, verify the stored digest, re-read account state under the write lock and record success or failure.
- L79  `SQL`  Find the supplied username and retrieve credential fields for internal verification. Only the public record is returned to the screen.
- L89  `SQL`  Reread by integer user ID before updating counters. A changed auth_version between reads invalidates the attempt.
- L95  `SQL`  On success, clear failures and retry_after on this account.
- L102  `SQL`  On failure, persist the new counter and retry timestamp. The user-facing exception comes after the transaction finishes so the failure is retained.
- L114  `AuthService.check_password`  Recompute the signed-in user's password digest and reject a mismatch.
- L116  `SQL`  Read the current user's salt, work factor and saved digest for reauthentication.
- L121  `AuthService.change_password`  Require the current password and matching new passwords. Reset credentials and sign out.
- L128  `AuthService.session_key`  Return the signed-in ID and credential version together. No password is retained.
- L131  `AuthService.still_active`  Check whether this pair still belongs to an active account before unlocking.
- L133  `SQL`  A matching active ID and version is evidence that the locked session is still current.
- L138  `AuthService.logout`  Clear the saved ID and version. The next protected operation must establish a new session.
- L142  `AuthService.current_user`  Open a read transaction and delegate to require_user for a current public account record.
- L146  `AuthService.require_user`  Match the remembered ID and version with an active row. Clear invalid sessions and optionally require the administrator role.
- L148  `SQL`  Match the remembered ID, Active status and version. Return public fields only. No row means the session has expired.
- L159  `AuthService.create_receptionist`  Check the current administrator, validate inputs, create credentials, add a receptionist and log who created the account.
- L170  `AuthService._insert_user`  Insert the account with Active status and today's date. Return the integer ID and translate a duplicate username into a field error.
- L172  `SQL`  Insert the validated profile, digest, salt, cost, role, status and creation date. lastrowid gives the new staff ID.
- L183  `AuthService.list_users`  Admin only. Search public name and username fields without exposing credential columns.
- L187  `SQL`  Search public names and usernames for a case-folded term. An empty term matches every account. Sort by normalized name then username.
- L195  `AuthService.update_user`  A short wrapper for editing details while keeping the current password.
- L198  `AuthService.edit_account`  Update identity fields and optionally reset the password together. A username conflict rolls back both changes and their audit rows.
- L208  `SQL`  Change display name and username for one ID. A uniqueness error cancels the entire edit, even an earlier password reset in that transaction.
- L217  `AuthService.reset_password`  Authorize the administrator, check the account exists, validate matching passwords and use the shared reset routine.
- L224  `AuthService._reset`  Store a new salt and digest, increment auth_version, clear lock counters and record a reset.
- L225  `SQL`  Replace credential data, increment auth_version to revoke earlier sessions and clear retry information.
- L234  `AuthService.set_account_status`  Check the status choice and protect the last active administrator. Update status, invalidate old sessions and log the change.
- L241  `SQL`  Count active administrators before allowing one to become inactive. An answer of one blocks the change.
- L246  `SQL`  Save the status and increment auth_version, making the previous session invalid.
- L254  `AuthService._get_account`  Return role and status for one account or raise a missing-account error.
- L255  `SQL`  Read just role and account_status to check a target account before managing it.
- L264  `setup`  A convenience function that creates an AuthService and delegates first-time setup.
- L268  `authenticate`  Sign in with a new AuthService and return a ready Clinic. Used by scripts and tests.
- L276  `needs_setup`  A module-level shortcut for the service's setup check.

### users.py

Builds the administrator's modal for creating receptionists, editing staff, changing passwords and changing account status.

- L7  `staff_dialog`  Build four entries for name, username, password and confirmation. Mask password fields and allow blank password fields when editing.
- L34  `staff_dialog.finish`  Close the dialog, reload the caller and show a status message.
- L39  `staff_dialog.toggle`  Confirm activation or deactivation of another account, then call the account service. The window hides this action for the signed-in user.
- L54  `staff_dialog.save`  Read entries in creation order. Create or edit, show validation messages inline, and sign out when the current user changes their own password.

### dashboard.py

Turns live counts into six statistic cards, a recent-registration table and a Matplotlib chart.

- L8  `chart`  Destroy an older chart, then draw bars for ages or a ring for gender. Handle zero patients with a neutral ring and avoid division by zero. Embed the figure in Tk.
- L52  `chart.inspect`  A mouse event checks which bar contains the pointer and shows its full label and value.
- L87  `chart.layout_legend`  Move the legend and put percentages below labels when the plot is narrow. Matplotlib sends the new canvas size.
- L106  `DashboardPage`  A dashboard frame that rebuilds its displayed values from the patient service.
- L107  `DashboardPage.__init__`  Build colored cards, a View all link, a single-selection recent table and a chart holder. Call refresh immediately.
- L149  `DashboardPage.__init__.fit_caption`  Use available card width to wrap its caption. Capture the right caption for each resize handler.
- L220  `DashboardPage.__init__.view`  Open patient details using the patient_id in the selected recent-report row.
- L229  `DashboardPage.refresh`  Fetch summary and recent records, set card labels, refill the grid and draw male, female and other counts.
- L241  `DashboardPage.open_metric`  Use the clicked card to open the matching list and apply a date or status filter when needed.
- L248  `DashboardPage.change_panel`  Switch between patient activity, upcoming bookings, recent trends and the administrator's billing totals.

### analytics.py

Grouped clinic reports. Only developer-defined SQL fragments enter query text.

- L67  `Analytics`  A small set of role-aware report methods. The interface accepts a report name, never arbitrary SQL from the operator.
- L68  `Analytics.report_names`  Return common report names. Append visit and finance choices only for administrators.
- L75  `Analytics.grouped`  Check the user's role, validate the two dates and group counts or monetary sums. Return the rows and total.
- L88  `SQL`  Use a fixed report definition, bind date limits and now, group by the first selected expression, then sort. SUMS defines the money reports.
- L97  `Analytics.overview`  Read dashboard cards and upcoming bookings. Only the administrator receives clinical and payment aggregates.
- L101  `SQL`  Use count and conditional counts for doctors, availability, all bookings, today's bookings, upcoming and completed appointments.
- L115  `SQL`  Join bookings to patient and doctor names. Read the next ten active appointments in time order.
- L123  `SQL`  Count all recorded encounters for the administrator.
- L124  `SQL`  Add charges and receipts on non-cancelled bills. Count bills with a balance and handle an empty table.

### reports.py

A report selector combines inclusive date filters, presets, a live table, a chart and administrator CSV export.

- L13  `ReportsPage`  Build patient summaries and the other permitted reports on a shared page.
- L14  `ReportsPage.__init__`  Build a report choice, two date fields, date pickers, presets, refresh and export controls, then the table and chart.
- L70  `ReportsPage.preset`  Choose today, Monday through today or the first of this month through today. Apply both dates together.
- L78  `ReportsPage.clear`  Empty both date inputs and request the all-dates report.
- L83  `ReportsPage.refresh`  For registrations, show totals, daily rows and age bars. Otherwise request grouped results and plot up to five groups. Keep the full result in the table.
- L119  `ReportsPage.export`  Validate by refreshing, ask for a CSV destination, export only if a path was chosen and show the exported row count.

### reporting.py

Checks date ranges and turns administrator-authorized rows into a CSV with consistent headers and safer spreadsheet text.

- L12  `csv_cell`  Prefix a single quote on text starting with a tab or line break, or a formula-like symbol after leading whitespace. Other cells pass through.
- L20  `ReportService`  A small service wrapping a PatientService. It adds period validation and file handling.
- L21  `ReportService.__init__`  Keep the PatientService supplied by Application.
- L24  `ReportService.statistics`  Validate optional endpoints, unpack them into report and return both statistics and daily rows.
- L27  `ReportService.export`  Fetch authorized rows, reject non-CSV and database paths, write a UTF-8 file with a byte order mark, replace the destination, clean up and log the row count.
- L32  `ReportService.export_group`  Get authorized grouped rows, choose Count or ETB and delegate the file write.
- L40  `ReportService.write`  Check administrator access inside a writer transaction. Save the file and record an export event.
- L49  `ReportService.write_file`  Write spreadsheet-safe cells to a temporary UTF-8 file beside the destination and rename it atomically.

### settings.py

The scrollable preferences page separates per-device appearance from shared database settings and administrator maintenance.

- L27  `Settings`  A page frame containing a scrolling list of preferences, account actions and database tools.
- L28  `Settings.__init__`  Both roles see appearance, size and password controls. Administrators also get timeouts, booking duration, backup and restore.
- L37  `Settings.__init__.option`  Lay out an icon, heading and short note in a reusable panel, leaving room for the control on its right.
- L68  `Settings.__init__.reset`  Ask before clearing all sample records. Request a safety copy and optionally reload examples. This only affects a demo workspace.
- L82  `Settings.__init__.switch`  Confirm sign-out and open the other workspace with its own set of accounts.
- L123  `Settings.__init__.set_duration`  Pass a selected minute value to Clinic.change_duration and announce success.
- L140  `Settings.__init__.save`  Ask for a new SQLite filename. If the user picks one, call Clinic.backup and display the verified result.
- L149  `SQL`  Hand the chosen file path to Clinic.backup. SQLite access and the permission check live in the clinic service.
- L156  `Settings.__init__.update_timeout`  Save minutes and convert them to seconds for the local timer.
- L169  `Settings.__init__.restore`  Let an administrator select a database and then request reauthentication.
- L211  `credentials`  Collect the current password for changing credentials or restoring a selected backup.
- L232  `credentials.save`  Ask for explicit replacement confirmation when restoring. Sign out after either successful sensitive operation.

## Team lab · linked care and payment history

### encounters.py

Visits, bills and payments. Amounts in SQLite are integer hundredths of one birr.

- L10  `check_links`  Resolve patient and doctor IDs again. Reject a linked appointment belonging to another patient or doctor.
- L23  `past_date`  Validate a Gregorian date, reject future entries and return ISO text.
- L30  `post_payment`  Check method, day, balance and cancellation status. Save a payment event and change the paid amount together.
- L38  `SQL`  Insert a new payment with amount, method, date, operator and timestamp.
- L43  `SQL`  Increase paid and revision together. A stale second payment now fails its version check.
- L49  `Encounters`  Authorized methods for medical history and billing.
- L50  `Encounters.save_medical`  Validate symptoms, diagnosis, treatment and medication. Reject an exact duplicate and ask before recording a different same-day visit.
- L57  `SQL`  Find all other encounters for this patient on this date.
- L84  `Encounters.save_bill`  Validate links, amount and service. Create an unpaid bill or edit an eligible one. Any initial payment belongs to the same transaction.
- L98  `SQL`  Check for another live bill with matching patient, service, date, amount and optional booking. IS also matches two NULL links.
- L120  `Encounters.pay`  Reload the selected bill, reject a stale revision and apply one additional payment.
- L125  `Encounters.cancel_bill`  Allow an administrator to cancel only an open bill with no payments. Keep its history.
- L133  `Encounters.history`  Return formatted payments in entry order for one existing bill.
- L138  `SQL`  Read the payment history in event ID order.

### billing.py

Payment dialog and on-screen receipt for a selected bill.

- L27  `payment`  Open a form for the selected unpaid or partially paid bill. The balance sets the payment limit.
- L47  `payment.submit`  Send the amount, method and date to Clinic.pay. Refresh and acknowledge a committed payment.
- L64  `receipt`  Read a bill and its history, then show a read-only receipt with the patient's ID, charge, balance and payment events.

### config.py

Shared constants instead of functions. It defines the default and legacy database paths, asset location, login policy, enumerated choices, ID prefixes, menu labels, icons and receptionist permissions.

- L82  `demo_path`  Return the separate file reserved for the automatic classroom demonstration.
- L86  `default_path`  Resolve the legacy or current location. When both exist require an explicit path.

### samples.py

Fictional Ethiopian records for a separate, explicitly marked classroom database.

- L71  `sample_state`  Return a saved demonstration state or None for a standard workspace.
- L72  `SQL`  Check for a persistent demo marker in settings.
- L76  `seed`  Use predefined classroom data. Insert parents first, then related bookings, visits, bills and payment events. The caller owns the transaction.
- L82  `seed.day`  Convert a day offset into a Gregorian date relative to today.
- L162  `SQL`  Add a payment with its linked bill and operator.
- L168  `SQL`  Mark the examples as loaded. A new login will not reseed them.
- L173  `reset_demo`  Verify permission and confirmation. Back up the file and clear demonstration rows. Optionally reload the examples with new IDs in the same transaction.
- L180  `SQL`  Clear only the six demo tables, starting with the tables that reference others.
- L181  `SQL`  Mark the demo empty. Records stay cleared across restarts.

### team.py

The class presentation plan is independent of KERGA user accounts.

- L19  `assignments`  Return five proposed name and topic pairs. Use the saved plan when available.
- L22  `SQL`  Get the locally saved JSON list of five pairs.
- L28  `save_assignments`  Check administrator access and validate each name and topic before saving the team's plan.
- L34  `SQL`  Store the list as one text setting, replacing only the presentation plan.
- L41  `edit_team`  Show five editable pairs with buttons for exchanging topics.
- L59  `edit_team.swap`  Keep both names and exchange the two responsibility strings. Remainder division wraps row five to row one.
- L84  `edit_team.save`  Read the entries in order and persist the revised plan separately from account roles.

### tools/demo_data.py

A command-line teaching tool that creates a separate fictional clinic. Run it as a module from the project folder.

- L14  `main`  Ask for a new administrator, refuse the default or an existing file, then use the same demo initialization as the application.

## Team verification

### tests/__init__.py

An empty package marker. It helps Python resolve imports such as tests.test_gui and lets unittest discover the test modules consistently.


### tests/test_clinic.py

Focused validation and clinic tests using temporary databases, including concurrent writes and migration from the previous schema.

- L30  `ValidationTests`  Groups input checks that can run without the GUI.
- L31  `ValidationTests.test_local_and_international`  Local, international and parenthesized mobile numbers normalize to one stored form.
- L40  `ValidationTests.test_invalid_phones`  Empty, alphabetic, incorrectly prefixed and unsupported numbers fail.
- L44  `ValidationTests.test_calendar`  Check the leap-day boundary, newborn age, missing and invalid dates and future birthdays.
- L52  `ValidationTests.test_exact_money`  Convert 0.29 exactly to 29 cents and reject negative, exponent, comma and overprecise amounts.
- L58  `Base`  A shared unittest base for service tests. Subclasses reuse the same temporary setup.
- L59  `Base.setUp`  Temporarily lower the hash cost, create a fresh file, set up a test administrator and sign in.
- L71  `Base.register`  Register a standard fictional patient with optional field changes.
- L74  `Base.other`  Create a different patient for relationships or scheduling tests.
- L77  `Base.warn`  Expect a DuplicateReview and return the captured exception so the test can inspect its ticket.
- L82  `Base.receptionist`  Create a receptionist and return a second signed-in service with limited access.
- L87  `AccountTests`  Tests identity, permissions and backup behavior.
- L88  `AccountTests.test_setup_once`  Reject another administrator setup after enrollment.
- L93  `AccountTests.test_no_plaintext`  Inspect test database bytes for the sample password and check the public staff output.
- L97  `AccountTests.test_lockout`  Five bad attempts temporarily block even the right password.
- L103  `AccountTests.test_reception_limits`  A receptionist can register but cannot read restricted tables, write doctors or duration, or delete.
- L112  `AccountTests.test_revocation`  Deactivation invalidates a previous session and prevents a fresh login.
- L119  `AccountTests.test_logout`  A service retained after logout cannot query patients.
- L123  `AccountTests.test_backup`  Back up once, reject reuse of that filename and verify the saved copy opens with one patient.
- L126  `SQL`  Call the same backup service as Settings with a temporary destination and verify it can be reopened.
- L131  `PatientTests`  Tests review levels, revisions and identifier allocation.
- L132  `PatientTests.test_required`  Blank out each required field one at a time. Each attempted save must fail.
- L136  `PatientTests.test_ethiopic`  Save an Ethiopic name and verify the stored whitespace is normalized.
- L140  `PatientTests.test_matching_phone_cancel`  Equivalent phone formats produce a level 2 warning. Without confirmation the count stays one.
- L147  `PatientTests.test_shared_phone_and_unchanged_update`  Confirm a family contact once and change only the address without a second phone-only prompt.
- L155  `PatientTests.test_potential`  Keep the name and either birthday or number. Expect a level 3 warning.
- L160  `PatientTests.test_name_only`  Share a name alone and allow both people.
- L164  `PatientTests.test_high_override_and_log`  Require a reason at level 4 and check the log contains actor, IDs and explanation.
- L177  `PatientTests.test_exclude_self`  An edit excludes its own row, but reusing its old revision fails.
- L182  `PatientTests.test_changed_patient_match`  Change an existing patient to match someone else and expect level 4.
- L187  `PatientTests.test_new_match_requires_review`  Add a new match after receiving a ticket. The original ticket must trigger a fresh review.
- L196  `PatientTests.test_never_reuse`  Delete the first record. The next generated ID must end in 000002.
- L201  `PatientTests.test_concurrency`  Two simultaneous identical registrations produce one saved row and one warning.
- L202  `PatientTests.test_concurrency.book`  Each worker returns the saved ID or a warning marker so the test can compare outcomes in either order.
- L211  `PatientTests.test_parallel_unique_ids`  Six simultaneous distinct registrations must receive six different codes.
- L219  `MigrationTests`  Exercises conversion of known legacy data into the current model.
- L220  `MigrationTests.legacy`  Build an old two-table database using original.sql, copying the nine old account columns and inserting example rows.
- L223  `SQL`  Read one test account to recreate the old nine-field user row.
- L225  `SQL`  Execute the old schema fixture. One test adds a UNIQUE phone constraint to reproduce an older installation.
- L230  `SQL`  Bind only the first nine user values, matching the old table before account-version columns were added.
- L232  `SQL`  Create simulated older patients with a numeric age and a known registration date and registrar.
- L240  `MigrationTests.test_preserve_legacy`  Compare the backup with the original, inspect normalized and flagged records, then confirm the next suffix follows the highest imported code.
- L269  `MigrationTests.test_duplicate_id`  Old and old refer to the same imported identifier under the case-insensitive constraint.
- L273  `MigrationTests.test_same_number`  Check migration of two patients sharing a number.
- L278  `SchedulingTests`  Exercises appointments, history, billing and linked deletion.
- L279  `SchedulingTests.setUp`  Build tomorrow's 09:00 booking with a patient, an available doctor and an alternative doctor.
- L290  `SchedulingTests.book`  Save a copy of the test booking with any specified changes.
- L293  `SchedulingTests.test_patient_and_doctor_conflicts`  Reject overlapping starts involving the doctor or patient, then accept an adjacent 09:30 booking.
- L300  `SchedulingTests.test_past_invalid_missing`  Reject invalid times, a past date, missing links and a terminal initial status.
- L311  `SchedulingTests.test_unavailable`  Change an alternative doctor to Inactive and verify a new booking is blocked.
- L316  `SchedulingTests.test_status`  Move through confirmation to cancellation, reject reopening and allow the freed slot to be booked.
- L324  `SchedulingTests.test_atomic_booking`  Try the same booking concurrently. Only one can be saved.
- L325  `SchedulingTests.test_atomic_booking.attempt`  Convert a validation exception into a blocked outcome for the thread comparison.
- L334  `SchedulingTests.test_slot_length`  Save a 60-minute visit, change the default to 15 and show that the original hour still blocks 09:45.
- L341  `SchedulingTests.test_history_and_finance`  Check a patient's history and balance, reject overpayment and show that a linked row prevents the whole selected deletion.
- L370  `SchedulingTests.test_csv`  Write a CSV and verify the date-of-birth header exists.
- L378  `UpgradeAndRecoveryTests`  Checks fixed-line contacts, unknown databases, atomic password changes and imported codes.
- L379  `UpgradeAndRecoveryTests.test_fixed_line_normalization`  Confirm a valid 011 number becomes international format.
- L382  `UpgradeAndRecoveryTests.test_unsupported_schema_is_unchanged`  Try opening an unrelated schema. It must be rejected and its bytes must stay identical.
- L385  `SQL`  Create an unrelated table as a negative test. Opening it as KERGA must leave its bytes unchanged.
- L393  `UpgradeAndRecoveryTests.test_atomic_account_reset_and_revocation`  Roll back a combined password and duplicate-name edit, then perform a valid reset and reject the old session.
- L402  `UpgradeAndRecoveryTests.test_manual_id_rejected_after_delete`  A deleted explicit ID stays reserved and the next generated suffix advances past it.

### tests/test_system.py

End-to-end service tests for the original field vocabulary, permissions, account operations, registration queries, reporting and CSV.

- L21  `KergaTests`  One unittest class sharing setup helpers and a fresh database per test.
- L22  `KergaTests.setUp`  Create isolated database and service instances, random test passwords and a temporary lower hash cost.
- L37  `KergaTests.setup_admin`  Enroll an administrator and optionally sign in with a different username case.
- L42  `KergaTests.setup_staff`  Add a receptionist and retrieve the public account through a search.
- L46  `KergaTests.patient`  Make patient dictionaries using the older public field names. Translate test ages into real January birthdays and optionally vary identity fields.
- L67  `KergaTests.test_successful_administrator_setup_salts_and_second_setup`  Verify enrollment happens once and the stored credentials include salt and hash data.
- L74  `SQL`  Inspect an isolated test account to check the digest, salt and test-only iteration count.
- L81  `KergaTests.test_setup_requires_long_matching_passwords`  Test short or mismatched setup passwords.
- L88  `KergaTests.test_successful_login_case_insensitive_and_logout`  Verify case-insensitive login and that logout clears access.
- L96  `KergaTests.test_incorrect_password_rejected`  Reject a wrong password for a known user.
- L101  `KergaTests.test_unknown_username_rejected`  Reject an unknown username.
- L105  `KergaTests.test_empty_credentials_rejected`  Reject missing login values before account lookup.
- L111  `KergaTests.test_disabled_account_rejected_and_active_session_revoked`  Deactivate an account and reject both old access and later sign-in.
- L124  `KergaTests.test_duplicate_username_rejected_case_insensitively`  Reject duplicate usernames after normalization.
- L130  `KergaTests.test_last_active_administrator_cannot_be_deactivated`  Prevent disabling the last active administrator.
- L136  `KergaTests.test_receptionist_cannot_manage_staff_or_export`  Deny staff administration and CSV to reception. Still allow ordinary registration, updates and report counts.
- L161  `KergaTests.test_admin_can_find_update_and_reset_staff`  Verify administrator lookup, staff details changes and password reset.
- L174  `KergaTests.test_successful_registration_normalizes_identifier_and_applies_defaults`  Trim and uppercase an explicit code, default the blood group, compute newborn age and record the registrar.
- L185  `SQL`  Read the registrar ID after creating a patient and compare with the current administrator.
- L188  `KergaTests.test_blank_required_patient_fields_are_rejected`  Reject blank required values, including a supplied but blank explicit ID.
- L198  `KergaTests.test_duplicate_patient_id_rejected_but_names_and_phones_can_repeat`  Reject reused IDs, then exercise review for a shared identity with a different code.
- L209  `KergaTests.test_invalid_age_rejected_and_130_accepted`  Reject impossible or very old birth dates while accepting age 130.
- L218  `KergaTests.test_invalid_phone_rejection_and_valid_formatted_numbers`  Reject invalid numbers and normalize a valid formatted international number.
- L227  `KergaTests.test_search_id_name_phone_gender_and_status`  Exercise ID, name, local and international phone matching and optional gender and status conditions.
- L243  `KergaTests.test_unsuccessful_search_and_sql_parameters`  Check that a failed search is empty and special input stays a query parameter.
- L250  `KergaTests.test_update_preserves_id_registration_date_and_author`  Keep the original ID, date and registrar on update.
- L254  `SQL`  Set a fixed earlier registration date so the edit test can detect an unintended date change.
- L263  `SQL`  Confirm the original staff link survives a patient update.
- L266  `KergaTests.test_single_deletion`  Delete a single selected patient.
- L273  `KergaTests.test_multiple_deletion_leaves_unselected_patients`  Delete only requested patients and preserve the unselected ones.
- L280  `KergaTests.test_bulk_deletion_rolls_back_stale_selection`  Include a missing ID in a batch and verify earlier changes roll back.
- L287  `KergaTests.test_unauthorized_deletion_rejected`  Deny a receptionist's deletion request.
- L296  `KergaTests.test_database_persists_after_reopening`  Reopen the same database file and check stored information is still there.
- L306  `KergaTests.test_foreign_key_enforcement_on_new_connections`  Deliberately reference a nonexistent registrar to check foreign keys on another connection.
- L311  `SQL`  Deliberately use an absent staff ID. The test expects a foreign-key exception from SQLite.
- L313  `KergaTests.test_dashboard_statistics_reflect_mutations_and_dates`  Compare summary counts and recent ordering before and after registration, edit and deletion.
- L320  `SQL`  Move one fictional registration to an older date to distinguish today's count from the total.
- L331  `KergaTests.test_date_filtered_reports_age_groups_and_safe_csv_export`  Verify inclusive filtering, age groups, reversed range rejection and quoting of a formula-like address in CSV.
- L336  `SQL`  Move one row to a fixed date to check a one-day inclusive report and CSV.

### tests/test_expansion.py

Independent checks for migration, new clinic services, roles and recovery.

- L22  `ExpandedTests`  Exercises the version 2 features on private temporary databases.
- L23  `ExpandedTests.setUp`  Prepare one patient, doctor and fictional form values for independent tests.
- L41  `ExpandedTests.test_doctor_shared_phone_and_schedule_warning`  Check doctor shared phone and schedule warning.
- L57  `ExpandedTests.test_doctor_phone_can_match_patient`  Check doctor phone can match patient.
- L61  `ExpandedTests.test_medical_fields_safe_history`  Check medical fields safe history.
- L75  `ExpandedTests.test_linked_appointment_consistency`  Check linked appointment consistency.
- L90  `ExpandedTests.test_ledger_status_and_immutability`  Check ledger status and immutability.
- L113  `ExpandedTests.test_rollback_and_cancellation`  Check rollback and cancellation.
- L124  `ExpandedTests.test_simultaneous_payments`  Check simultaneous payments.
- L127  `ExpandedTests.test_simultaneous_payments.attempt`  Check simultaneous payments.attempt.
- L138  `ExpandedTests.test_grouped_dates_and_export`  Check grouped dates and export.
- L153  `ExpandedTests.test_reception_permissions_and_timeout`  Check reception permissions and timeout.
- L170  `ExpandedTests.test_filter_actor_module_and_date`  Check filter actor module and date.
- L176  `ExpandedTests.test_failed_login_is_generic_and_audited`  Check failed login is generic and audited.
- L185  `ExpandedTests.test_change_own_password_revokes_sessions`  Check change own password revokes sessions.
- L193  `ExpandedTests.test_backup_restore_and_safety_copy`  Check backup restore and safety copy.
- L196  `SQL`  Create a valid test backup.
- L209  `ExpandedTests.test_wrong_schema_no_admin_or_inconsistent_backup`  Check wrong schema no admin or inconsistent backup.
- L220  `SQL`  Create one temporary backup per negative test.
- L222  `SQL`  Intentionally damage a test copy to check rejection.
- L227  `ExpandedTests.test_restore_failure_rolls_back`  Check restore failure rolls back.
- L229  `SQL`  Save the initial state before simulating a failure during restoration.
- L235  `ExpandedTests.test_previous_version_preserves_payments_and_sequences`  Check previous version preserves payments and sequences.
- L239  `SQL`  Copy the temporary staff account to the older schema.
- L241  `SQL`  Read the source account from the isolated fixture.
- L243  `SQL`  Use placeholders for every patient column.
- L245  `SQL`  Read a single fictional patient.
- L247  `SQL`  Simulate a paid amount stored before payment history was supported.
- L260  `ExpandedTests.test_conflicting_database_names`  Check conflicting database names.
- L271  `ClassroomTests`  Verify the preloaded fictional data, reset lifecycle and separation from standard accounts.
- L272  `ClassroomTests.setUp`  Create both a standard test database and a different demo database.
- L278  `ClassroomTests.test_clean_install_starts_demo_and_preserves_explicit_paths`  Check clean install starts demo and preserves explicit paths.
- L289  `ClassroomTests.test_samples_edit_restart_clear_reset`  Check samples edit restart clear reset.
- L312  `ClassroomTests.test_demo_isolation_permissions_and_rollback`  Check demo isolation permissions and rollback.
- L324  `SQL`  Back up the classroom file to test rejection of a cross-workspace restore.

### tests/test_gui.py

Opt-in integration tests. They instantiate real Tk widgets on a display, use temporary files and replace prompts with controlled test responses.

- L12  `DesktopTests`  The class runs only when KERGA_RUN_GUI_TESTS is set to 1. It needs a graphical display.
- L13  `DesktopTests.setUp`  Make an Application without the splash. Use random test credentials, replace message dialogs and schedule cleanup.
- L30  `DesktopTests._close`  Cancel pending Tk timers, destroy the test window and assert that no unexpected callback errors were recorded.
- L36  `DesktopTests._mock`  Start a temporary patch and register its cleanup with unittest.
- L42  `DesktopTests._set`  Replace the text in a single-line widget.
- L49  `DesktopTests.sign_in`  Fill login controls, focus the password entry and generate an Enter event to test the binding.
- L59  `DesktopTests.setup_admin`  Submit administrator setup and verify the staff menu appears after login.
- L72  `DesktopTests.register`  Fill and submit a fictional patient form. Check the inline error text.
- L91  `DesktopTests.acknowledge`  Check the grab belongs to the success window and press Done.
- L97  `DesktopTests.test_setup_and_login_artwork_resizes_with_window`  Verify high-resolution source dimensions, image-to-window fit and form bounds in two window sizes.
- L116  `DesktopTests.test_text_size_across_pages_and_restart`  Try all display sizes, check table and form fonts and the chart legend, restart the application and verify Large is remembered.
- L153  `DesktopTests.test_administrator_patient_workflow_and_reports`  Drive registration, validation, search, edit, single and multiple deletion, live dashboard and CSV through the GUI.
- L202  `DesktopTests.test_staff_management_permissions_navigation_and_resize`  Visit all destinations at two sizes, add and edit staff, switch to reception and verify restrictions.
- L253  `DesktopTests.test_details_tabs_and_booking`  Open patient tabs, create a doctor and check that a booking made with a preselected patient appears in history.
- L291  `DesktopTests.test_duplicate_cancellation_and_override`  Drive both cancel and confirmed override paths of the duplicate dialog.
- L297  `DesktopTests.test_duplicate_cancellation_and_override.find`  Recursively search descendants for a button with the desired label.
- L305  `DesktopTests.test_duplicate_cancellation_and_override.click`  Interact with a modal after it opens so the test can proceed while wait_window runs.
- L323  `DesktopTests.test_theme_lock_and_sidebar`  Test sidebar collapse, dark appearance, fixed username at unlock and absence of the password in saved preferences.
- L340  `DesktopTests.test_calendar_searchable_selectors_and_billing`  Use the Today button and a searchable patient selector, then create a bill and check its calculated balance.
- L348  `DesktopTests.test_calendar_searchable_selectors_and_billing.descendants`  Walk nested widget children recursively so the test can locate actual controls.
- L398  `DesktopTests.filled_form`  Create a populated unsaved patient form to test failure and confirmation paths.
- L411  `DesktopTests.test_registration_confirmation_and_double_click`  Check registration confirmation and double click.
- L434  `DesktopTests.test_registration_storage_failure_keeps_form`  Check registration storage failure keeps form.
- L447  `DesktopTests.test_idle_lock_closes_success_and_invalidates_after_reset`  Check idle lock closes success and invalidates after reset.
- L474  `DesktopTests.test_payment_receipt_reports_and_dark_dashboard`  Check payment receipt reports and dark dashboard.
- L510  `DesktopTests.test_demo_reset_and_team_editor`  Check demo reset and team editor.
- L534  `DesktopTests.test_dashboard_shortcuts_and_sample_scope`  Check dashboard shortcuts and sample scope.

## SQL files

### schema.sql

- L1  USERS • One account per integer user_id. AUTOINCREMENT assigns numbers. NOCASE UNIQUE prevents repeated usernames ignoring ASCII case. CHECK limits role, status and positive hash cost. Migration adds session and failure columns.
- L13  COUNTERS • Keep one row per business kind. The last suffix starts at zero so the first normal number is one.
- L16  ISSUED • The pair (kind, id) must be unique. Removing a patient leaves this reservation in place. The ID comparison ignores ASCII case.
- L19  PATIENTS • Store an ID, readable name, comparison key, optional birth date for migration, contact, review flag, status and registration facts. registered_by references users. Each editable row starts at revision 1.
- L26  Registration index • Help SQLite find patients registered within a period. The old table used a different date column.
- L27  Phone index • Speed up candidate lookups while allowing relatives to share one value.
- L28  Name and date index • A combined lookup on name_key and dob narrows duplicate candidates.
- L29  DOCTORS • Store stable doctor ID, contact, specialty, availability and version. Python checks the name and phone pair.
- L33  APPOINTMENTS • Each row links a patient and doctor, stores a local start plus 5 to 180 minutes, limits status values and records creation, update and revision data.
- L41  Doctor calendar index • Find starts for a specific doctor without reading unrelated doctors first.
- L42  Patient calendar index • Support the other half of the conflict search for the same patient.
- L43  MEDICAL • Link a patient and doctor to a visit date, diagnosis, treatment, notes and edit history fields.
- L49  Visit history index • Group a patient's visits by date for chronological lookup.
- L50  BILLS • A patient link and a service describe the charge. Integer cents and CHECK rules enforce a positive total and paid between zero and total.
- L57  Bill history index • Support one patient's bills sorted by billing date.
- L58  LOGS • Record time, actor, action, target and detail. Actor is historical and has no enforced foreign key. Zero can identify a migration.
- L62  SETTINGS • One text value per unique name. This stores shared application choices.
- L63  Default duration • Only seed slot_minutes with 30 when missing. OR IGNORE preserves a previously saved value.
- L64  Schema version • Mark this database as version 1. The surrounding migration transaction can still roll back.
- L65  PATIENT_REPORT • A view is a named SELECT. Rename fields to the reporting vocabulary, calculate current age using age_years and expose rowid as a tie-breaker. It stores no second patient copy.

### schema_v2.sql

- L1  Keep the doctor's employment status separate from today's availability.
- L2  Store a registration date when known.
- L3  Link the registering staff account when known.
- L4  Convert the earlier Inactive availability to a separate status.
- L5  Add symptoms, allowing unknown legacy values.
- L6  Add prescribed medication without inventing older prescriptions.
- L7  Optionally link a visit to a booking.
- L8  Optionally link a bill to a booking.
- L9  Limit cancellation to a boolean and reject cancellation when money has been received.
- L10  Store positive integer payment events linked to bills. Only historical opening amounts can omit method and date.
- L18  Move earlier paid amounts into opening entries, preserving unknown dates.
- L19  Speed up receipt lookup per bill.
- L20  Support payment date reports.
- L21  Speed up linked visit checks.
- L22  Speed up linked bill checks.
- L23  Support date and status filters for appointments.
- L24  Store a module for new events and label old ones Legacy.
- L25  Record the operation outcome.
- L26  Mark earlier failed sign-ins as failures.
- L27  Seed the five-minute default lock.
- L28  Mark the completed structure as version 2 inside the transaction.

### tests/original.sql

- L2  Earlier staff table • Reproduce the nine original account columns so migration can add three new ones without changing users.
- L14  Earlier patient table • Store age directly as an integer, use patient_id and registered_date and link the registrar. The migration test can add a UNIQUE phone constraint when constructing this fixture.
- L28  Earlier index • Sort or search by registered_date. Conversion replaces this index to use registered.
