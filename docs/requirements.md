# KERGA 2.0 requirement traceability

This table follows the updated master prompt through the supplied part of section 38. The original lecturer document and chapter slides were unavailable. The mapping describes the implementation and classroom checks. It does not certify individual participation or a Windows test.

| Section | Evidence in the repository | How to verify |
| --- | --- | --- |
| 1–3 · Existing app and technology | Git baseline kerga-v1.1, main.py, requirements.txt | Launch offline, check the single CTk root and SQLite file |
| 4 · Widgets and validation | registration.py, ui.py, records.py | Enter a blank name, complete a record, search for an absent ID, cancel a multi-delete |
| 5–8 · Academic alignment | team-and-presentation.md, source-guide.md | Follow five roles, six chapters and named functions into the project |
| 9–11 · Identity | config.py, assets, Create KERGA Shortcuts.cmd | Inspect K mark, slogan, colors, local icons and launcher |
| 12–14 · Screens | login.py, auth_artwork.py, main.py, ui.py | Open a new file, create admin, sign in, resize and change theme |
| 15–16 · Registration | PatientForm.submit and ui.Success | test_registration_confirmation_and_double_click and test_registration_storage_failure_keeps_form |
| 17–18 · IDs and duplicates | database.allocate, patients.review_required | PatientTests covers concurrent IDs, matching levels and override audit |
| 19–20 · Age and linked details | validation.age, patient_page.details | test_preserve_legacy and test_details_tabs_and_booking |
| 21 · Doctors | Calendar.save_doctor, filters.py | test_doctor_shared_phone_and_schedule_warning |
| 22 · Bookings | appointments.py, records.py | SchedulingTests checks transitions, adjacency and collisions |
| 23 · Visits | Encounters.save_medical | test_medical_fields_safe_history and test_linked_appointment_consistency |
| 24 · Billing | encounters.py, billing.py, schema_v2.sql | test_ledger_status_and_immutability and test_simultaneous_payments |
| 25 · Dashboard | dashboard.py, Analytics.overview | test_dashboard_shortcuts_and_sample_scope |
| 26 · Reports | analytics.py, reports.py, reporting.py | test_grouped_dates_and_export, compare bill and receipt days |
| 27–28 · Login and roles | auth.py, Authorized.access | AccountTests, test_reception_permissions_and_timeout |
| 29–30 · Idle and revoked access | Application.tick, verify_session, AuthService.require_user | test_idle_lock_closes_success_and_invalidates_after_reset |
| 31 · Audit | database.log, filters.py, records.py | test_failed_login_is_generic_and_audited and test_filter_actor_module_and_date |
| 32–33 · Database | schema.sql, schema_v2.sql, migration.py | MigrationTests and test_previous_version_preserves_payments_and_sequences |
| 34–35 · Delete and search | Records.delete, matches, Clinic.delete | test_administrator_patient_workflow_and_reports and test_bulk_deletion_rolls_back_stale_selection |
| 36–37 · Theme and settings | settings.py, main.py | test_theme_lock_and_sidebar and test_text_size_across_pages_and_restart |
| 38 · Backup and restore | recovery.py | test_backup_restore_and_safety_copy, test_restore_failure_rolls_back and malformed backup tests |
| Later requests · sample data and exchangeable team | samples.py, team.py | ClassroomTests and test_demo_reset_and_team_editor |

## Visual assets

The supplied KERGA_Original_Design_HD.png file decodes as a 1536 × 1024 WebP image. The K mark, medical cross, green swoosh, internal diamonds, stethoscope, landscape and dashboard footer come from that board. Assets were converted to PNG, with transparent margins where needed. The Windows ICO contains several sizes. The authentication screens use the same original mark in both themes, with a white backing in dark mode.

Since version 1.1, the hospital image on the authentication screens is an AI reconstruction of the reference building at 1024 × 1536. It represents a fictional clinic. The application preserves the image proportions and draws the curved edge, footer waves and repeating diamond pattern at the actual window resolution. Text, forms, charts and navigation remain interactive. System fonts and the OS window frame differ between platforms.

The UI uses navy #0B3D5C, teal #0D9488, green #22C55E, mint #E6F4F1 and white, with supporting accessible text and action shades. The extended navigation scrolls when needed and can collapse. The login option remembers only a username. Password recovery is an administrator action in User Management. There is no public password reset link.

Outline icons are local rasterizations of Lucide Static 1.91.0. The original license and attribution are in `assets/icons/LICENSE.txt`. The supplied artwork stays associated with this project. Dependency wheels retain their package license files.

## Screens from the running program

![Administrator setup](screens/setup.png)

![Patient history and details](screens/details.png)

![Date-filtered registration reporting](screens/reports.png)

![Persistent confirmation](screens/success.png)

![Receipt with payment history](screens/receipt.png)

![Dark dashboard](screens/dark.png)

![Team editor](screens/team.png)
