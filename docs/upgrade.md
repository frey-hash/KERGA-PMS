# Upgrade and recovery

The original project ZIP contains source and a placeholder data directory. KERGA includes an upgrade path for the supplied two-table SQLite schema. Migration tests use fictional records created with the original SQL in `tests/original.sql`.

## Before opening a database

1. Close all running copies of both programs. Retain the previous project, database and any SQLite sidecar files together. Make an independent backup on protected storage.
2. Use a **copy** for the first run. Place the closed database copy at `data/carepoint.db` in the extracted project, or run `python main.py --database "path/to/copy.db"` in a configured environment. Check the path carefully. A nonexistent path creates an empty database.
3. If both `data/carepoint.db` and `data/kerga.db` exist, KERGA stops before upgrading either file. Select a database copy explicitly with `--database`. Separate databases never merge automatically.

## What KERGA changes

The migration acquires a write reservation, checks database integrity and compares the patient columns with the baseline. It creates a timestamped `.before-….bak` snapshot beside the database through SQLite's backup API and runs an integrity check. Keep the snapshot private. Schema changes and the patient copy occur inside one transaction.

The existing users table retains account IDs, salts, hashes, password iteration counts, roles and active states. Added columns support lockouts and session invalidation. The replacement patient table keeps original identifiers, names, gender, contacts, blood groups, status, addresses, dates and staff links. It has a non-unique phone index. Valid numbers become canonical text. Invalid numbers remain unchanged and are flagged. Registration IDs are reserved, including existing KRG numbers, and the counter advances beyond the highest existing KRG suffix. Historical IDs deleted before the upgrade cannot be recovered from the old schema.

The original age becomes historical information. Date of birth stays empty until staff confirm it. Reports place those records in **Unknown**. Staff can use **Patient Records → Needs review** to find incomplete records. A valid birth date and a valid contact are required when saving corrections. Repeated phone numbers survive import without a merge.

Patient counts and foreign keys are checked before commit. An error rolls back the upgrade. Unexpected schemas stop for review. The upgraded version uses a schema version marker and does not repeat the migration on subsequent launches.

## Verify and recover

Sign in with the original credentials, compare patient counts, inspect several original IDs and dates, and check the staff associations. Verify the unknown-age group and the shared numbers before using the upgraded copy. Do not open an upgraded file with the previous software.

For rollback, close every program using the database. Keep the upgraded file and its sidecars in a separate folder. Restore the verified pre-upgrade snapshot to a fresh path and open it with the original application from the `carepoint-baseline` Git tag. Changes made after the snapshot will remain only in the upgraded copy. For an ordinary KERGA backup, open a copy with `--database` and verify its contents before switching the default database.

## KERGA 1.x to 2.0

Keep the complete older installation closed and unchanged. Copy its closed database and matching sidecar files into a separate working directory and choose the copy with --database. An old file at the standard location is upgraded in place, only after a verified safety snapshot. Migration creates no sample data in an existing standard file. Unknown legacy start dates, staff details, clinical fields and payment methods stay unknown.

The v2 upgrade copies each earlier nonzero paid amount into one opening event. Its actual payment date is unknown. All-dates totals include it and date-limited receipt reports exclude it. Compare totals, patient IDs, login and appointment links before using the copy. To return to v1.1, use the pre-upgrade backup with the older application in a new folder.

## Restore a version 2 backup

In Settings, choose Back up and save to protected storage. Use a separate backup on another device if possible. Close other instances before restore. Confirm that you know the backup administrator's password. The software checks for an active account with structurally valid credentials but cannot prove you remember that password.

Choose Restore, pick a compatible copy, enter the current administrator password and explicitly confirm replacement. The source must match the workspace type and exact v2 schema. A pre-restore copy is saved beside the open database. Users, settings, records, payment events, counters and logs are replaced in one transaction. The application records the restoration, advances session versions and signs out. Sign in with the restored account. Treat this as replacement, never as a merge.

To undo an unintended demo reset, select the matching .before-demo-reset-*.bak snapshot **in the demo**. Restoring a snapshot also returns accounts, team settings and ID sequences to that point. Never publish backups, live databases or exported patient rows in Git.
