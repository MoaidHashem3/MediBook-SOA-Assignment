# MediBook-26 — Clinic Appointment System

MediBook lets patients register, see doctors and available slots, get a price quote, and book or cancel an appointment. The doctor dashboard shows appointments for a selected day and can mark visits complete. Email and SMS are simulated in the Notification console.

| Team | Clinic | Booking fee | Loyalty |
| --- | --- | --- | --- |
| 26 | MediBook-26 | 46.00 EGP, never covered by insurance | 10% off consultation after 5 completed visits |

## Architecture and prerequisites

The JSP/Servlet web app uses Java HttpClient and Gson to call five Flask REST services. Appointment coordinates booking, billing, and notifications. Each service owns its tables and uses REST for data owned by other services. The implementation uses **mysql-connector-python and parameterized raw SQL**, not SQLAlchemy.

| Component | Port |
| --- | --- |
| JSP / Tomcat 10.1 | 8080 |
| Appointment | 5001 |
| Doctor & Schedule | 5002 |
| Billing | 5003 |
| Patient | 5004 |
| Notification | 5005 |
| MySQL 8 | 3306 |

Install a Python interpreter (3.12 recommended), MySQL 8, JDK 17, Maven 3 and Tomcat 10.1. Use Postman for interactive API testing.

- `database/`: schema and sample doctors, slots, and insurance plans
- `services/`: five Flask services and a shared environment template
- `frontend/medibook-web/`: Maven JSP/Servlet project
- `postman/`: API collection for Phases 1–3
- `tests/testEndpoints.py`: sequential Python integration runner

## 1. Prepare MySQL

For a **fresh instance**, run the following in the MySQL client as an administrator, with paths relative to the repository root. Load the sample data once; it is not a reset or a repeatable migration.

```sql
SOURCE database/schema.sql
SOURCE database/sample_data.sql

CREATE USER 'clinic_user'@'localhost' IDENTIFIED BY 'replace_with_your_local_password';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
```

If the account already exists, use its configured password rather than recreating it. Register patients through the API/UI, not directly in MySQL, so the application hashes their passwords.

## 2. Configure and start the services

Copy `services/.env.example` to `services/.env` (PowerShell: `Copy-Item services/.env.example services/.env`; Bash: `cp services/.env.example services/.env`). Set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` for the MySQL instance. Leave the service URLs on `127.0.0.1` and `REQUEST_TIMEOUT=3` for a local run. Never commit `services/.env`.

From the repository root, create and activate a virtual environment:

```powershell
python -m venv .venv
. .venv/Scripts/Activate.ps1
```

On Bash, activate with `source .venv/bin/activate` instead. Install the five manifests:

```text
python -m pip install -r services/appointment/requirements.txt -r services/doctor/requirements.txt -r services/billing/requirements.txt -r services/patient/requirements.txt -r services/notification/requirements.txt
```

Run one command per terminal, with the same environment active:

```text
python services/appointment/app.py
python services/doctor/app.py
python services/billing/app.py
python services/patient/app.py
python services/notification/app.py
```

Check each service's `GET /health` on its listed port before trying a booking.

## 3. Build and deploy the web app

```text
cd frontend/medibook-web
mvn clean package -DskipTests
```

Deploy `target/medibook.war` to Tomcat's `webapps/` directory and start Tomcat. Open [http://127.0.0.1:8080/medibook/](http://127.0.0.1:8080/medibook/). The frontend's service URLs and timeout are in `src/main/resources/config.properties`. The doctor dashboard uses the existing signed-in session; there is no separate doctor login.