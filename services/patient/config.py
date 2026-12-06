"""Configuration for the Patient Service."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load the shared services/.env file
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Team configuration
TEAM_NUMBER = 26
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
SERVICE_NAME = "patient"
PORT = 5004

# Shared MySQL database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "clinic_system"),
    "connection_timeout": 3,
}

# Other microservices
BILLING_URL = os.getenv(
    "BILLING_SERVICE_URL", "http://localhost:5003"
)

APPOINTMENT_URL = os.getenv(
    "APPOINTMENT_SERVICE_URL", "http://localhost:5001"
)

# HTTP request timeout
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "3"))