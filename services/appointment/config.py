import os
from pathlib import Path
from dotenv import load_dotenv

# Load the shared services/.env file
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Team configuration
TEAM_NUMBER = 26
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"

# Booking rules
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT = 10

# database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "connection_timeout": 3,
}

# Other microservices
DOCTOR_SERVICE_URL = os.getenv(
    "DOCTOR_SERVICE_URL", "http://localhost:5002"
)

BILLING_SERVICE_URL = os.getenv(
    "BILLING_SERVICE_URL", "http://localhost:5003"
)

PATIENT_SERVICE_URL = os.getenv(
    "PATIENT_SERVICE_URL", "http://localhost:5004"
)

NOTIFICATION_SERVICE_URL = os.getenv(
    "NOTIFICATION_SERVICE_URL", "http://localhost:5005"
)

# HTTP request timeout
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "3"))

# Appointment Service port
PORT = 5001
