# Architecture and diagrams

## Three layers

| Layer | Modules | Responsibility |
| --- | --- | --- |
| Presentation | `main.py`, `ui.py`, `login.py`, `dashboard.py`, `patient_page.py`, `registration.py`, `records.py`, `reports.py`, `users.py` | Render frames and widgets, collect input, route callbacks and show feedback. `Application` owns the root and the current page. |
| Business logic | `auth.py`, `validation.py`, `operations.py`, `reporting.py` | Authenticate and verify authorization, validate and normalize inputs, perform patient and staff operations, aggregate statistics and export data. |
| Data | `database.py` | Initialize the schema and manage short-lived SQLite connections with foreign keys and transactions. |

The controller creates the services once and injects them into its pages through `app`. Pages call services and do not need SQL connections. Domain queries live with the service methods that enforce their business rules and execute through `Database.transaction()`. `config.py` contains the stable database path and the shared theme and allowed values.

## UML class diagram

```mermaid
classDiagram
    class Application {
        +sign_in(username, password)
        +navigate(destination)
        +logout()
    }
    class PatientPage {
        +save_patient(editing_id, fields)
        +edit_selected()
        +delete_selected()
    }
    class PatientForm {
        +load(patient)
        +clear()
    }
    class PatientRecords {
        +refresh()
        +show_all()
        +select_all()
    }
    class AuthService {
        +setup_admin(name, username, password, confirmation)
        +login(username, password) User
        +require_user(connection, admin_only) User
        +logout()
    }
    class User {
        +int user_id
        +str username
        +str role
        +str account_status
    }
    class PatientService {
        +register(fields) str
        +search(term, gender, status) list
        +update(patient_id, fields)
        +delete(patient_ids) int
        +dashboard()
    }
    class ReportService {
        +statistics(start, end)
        +export(destination, start, end) int
    }
    class Database {
        +initialize()
        +transaction(write)
    }
    Application --> AuthService
    Application --> PatientService
    Application --> ReportService
    Application --> PatientPage
    PatientPage *-- PatientForm
    PatientPage *-- PatientRecords
    AuthService --> User
    AuthService --> Database
    PatientService --> AuthService
    PatientService --> Database
    ReportService --> PatientService
```

## Use case diagram

```mermaid
flowchart LR
    Owner[Initial owner]
    Admin[Administrator]
    Reception[Receptionist]
    subgraph CarePoint
        Setup([Set up initial administrator])
        Auth([Sign in and sign out])
        Dashboard([Review dashboard])
        Register([Register patient])
        Find([Find and view patient])
        Edit([Update selected patient])
        Reports([View aggregate reports])
        Delete([Delete selected patients])
        Export([Export patient CSV])
        Accounts([Manage staff accounts and passwords])
    end
    Owner --> Setup
    Admin --> Auth & Dashboard & Register & Find & Edit & Reports
    Reception --> Auth & Dashboard & Register & Find & Edit & Reports
    Admin --> Delete & Export & Accounts
```

## Database relationship diagram

```mermaid
erDiagram
    USERS o|--o{ PATIENTS : registers
    USERS {
        integer user_id PK
        text full_name
        text username UK
        text password_hash
        text password_salt
        integer password_iterations
        text role
        text account_status
        text created_at
    }
    PATIENTS {
        text patient_id PK
        text full_name
        integer age
        text gender
        text phone
        text address
        text blood_group
        text status
        text registered_date
        integer registered_by FK
    }
```

Every newly registered patient receives the signed-in user's ID as the registering staff member. The schema permits a nullable foreign key, consistent with the assignment's table specification. Registration dates use ISO `YYYY-MM-DD` in the local computer's date so that SQLite can compare ranges directly.

## Patient registration flow

```mermaid
flowchart TD
    Open[Open Manage Patients] --> Input[Fill patient form and choose Register]
    Input --> Session{Signed-in account active?}
    Session -- No --> Denied[Show access error and return to sign-in]
    Session -- Yes --> Validate[Trim fields, normalize ID and validate inputs]
    Validate --> Valid{Fields valid?}
    Valid -- No --> Error[Show warning and keep form values]
    Valid -- Yes --> Insert[Attempt parameterized insert in transaction]
    Insert --> Result{Insert succeeded?}
    Result -- Duplicate ID --> Error
    Result -- Storage error --> Failure[Roll back and show database error]
    Result -- Yes --> Commit[Commit, refresh patient table and clear form]
    Commit --> Success[Display registration success]
    Success --> Dashboard[Recalculate totals when dashboard opens]
```

## Data and authorization flows

- Login loads a stored salt, digest and work factor, derives a candidate digest and compares it in constant time. A successful login retains the user ID for the session. Service calls fetch an active user from SQLite, so an inactive account is denied even if its window is still open.
- Write operations use `BEGIN IMMEDIATE` to reserve the SQLite write lock before checking roles or invariants. The administrator setup and last-admin check therefore remain consistent when two windows access the same database.
- Bulk deletion uses the selected patient IDs as parameters. If a requested row is missing or an error occurs, the context manager rolls back the full operation. Update statements omit patient ID, registration date and registering user from the fields they change.
- Dashboard and report metrics come from `COUNT` queries. Dashboard metrics and recent records share a read transaction. Reports use an inclusive range for both aggregates and daily rows. CSV export independently checks the administrator role and writes through a temporary file before replacing the chosen destination.
