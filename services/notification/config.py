import os
from pathlib import Path
from dotenv import load_dotenv

# Locate the shared .env file inside the services folder
ENV_PATH = Path(__file__).resolve().parents[1] / ".env"

# Load environment variables from that file
load_dotenv(ENV_PATH)

TEAM_NUMBER = 26

CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "connection_timeout": 3
}

APPOINTMENT_SERVICE_URL = os.getenv("APPOINTMENT_SERVICE_URL", "http://127.0.0.1:5001")
DOCTOR_SERVICE_URL = os.getenv("DOCTOR_SERVICE_URL", "http://127.0.0.1:5002")
BILLING_SERVICE_URL = os.getenv("BILLING_SERVICE_URL", "http://127.0.0.1:5003")
PATIENT_SERVICE_URL = os.getenv("PATIENT_SERVICE_URL", "http://127.0.0.1:5004")

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "3"))
