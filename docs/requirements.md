# Assignment coverage and visual implementation

| Requirement | Where to demonstrate it |
| --- | --- |
| Entry, dropdown, date picker, operation buttons, frames and grid | Register Patient, appointment form and staff editor |
| Treeview, sorting, search, filters and empty results | Patient Records and all record lists |
| Validation, duplicate prevention and success feedback | Patient registration, shared-number review, booking conflicts and bill validation |
| Single and multiple deletion confirmation | Select one row or Ctrl-select several rows as an administrator |
| Patient details and links | Double-click a row. Follow the appointment, medical and billing tabs |
| Dynamic age and summary counts | Dashboard, patient tables, inclusive reports and CSV |
| Role checks | Create a receptionist, sign out and compare menus and operations |
| Persistence and upgrade safety | Restart the program and review the migration tests and backup instructions |
| Version control and testing | Local Git history, baseline tag, unittest suites and GitHub Actions workflow |

The supplied specification ends during section 16. The medical record, doctor, bill, log and settings pages implement the visible navigation, linked-record and role requirements. The two-role policy, cumulative ETB payments and local-time booking rules are documented in the architecture guide. No assumptions about omitted pages of the specification are presented as lecturer requirements.

## Visual assets

The supplied KERGA_Original_Design_HD.png file decodes as a 1536 × 1024 WebP image. The K mark, medical cross, green swoosh, internal diamonds, stethoscope, landscape and dashboard footer come from that board. Assets were converted to PNG, with transparent margins where needed. The Windows ICO contains several sizes. The authentication screens use the same original mark in both themes, with a white backing in dark mode.

In version 1.1, the hospital image on the authentication screens is an AI reconstruction of the reference building at 1024 × 1536. It represents a fictional clinic. The application preserves the image proportions and draws the curved edge, footer waves and repeating diamond pattern at the actual window resolution. Text, forms, charts and navigation remain interactive. System fonts and the OS window frame differ between platforms.

The UI uses navy #0B3D5C, teal #0D9488, green #22C55E, mint #E6F4F1 and white, with supporting accessible text and action shades. The extended navigation scrolls when needed and can collapse. The login option remembers only a username. Password recovery is an administrator action in User Management. There is no public password reset link.

Outline icons are local rasterizations of Lucide Static 1.91.0. The original license and attribution are in `assets/icons/LICENSE.txt`. The supplied artwork stays associated with this project. Dependency wheels retain their package license files.

## Screens from the running program

![Administrator setup](screens/setup.png)

![Patient history and details](screens/details.png)

![Date-filtered registration reporting](screens/reports.png)
