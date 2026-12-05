"""Configuration for the Patient Service. All settings live here (ground rule 6)."""
import os

TEAM_NUMBER = 26
CLINIC_NAME = "MediBook-%d" % TEAM_NUMBER
SERVICE_NAME = "patient"
PORT = 5004
# Database: the shared clinic_system database. This service only touches `patients`.
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    # "user": os.getenv("DB_USER", "clinic_user"),
    # "password": os.getenv("DB_PASSWORD", "choose_a_password"),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", "choose_a_password"),
    "database": "clinic_system",
    "connection_timeout": 3,
}

# Other services this one calls
BILLING_URL = os.getenv("BILLING_URL", "http://localhost:5003")
APPOINTMENT_URL = os.getenv("APPOINTMENT_URL", "http://localhost:5001")  # used in Phase 3
# Every call to another service must use this timeout (ground rule 5)
REQUEST_TIMEOUT = 3
