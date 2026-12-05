from decimal import Decimal
import os


# Team configuration
TEAM_NUMBER = 26
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER

LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT = 10

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", "choose_a_password"),
    "database": os.getenv("DB_NAME", "clinic_system"),
}

# Other microservices
DOCTOR_SERVICE_URL = "http://localhost:5002"
BILLING_SERVICE_URL = "http://localhost:5003"
PATIENT_SERVICE_URL = "http://localhost:5004"
NOTIFICATION_SERVICE_URL = "http://localhost:5005"

REQUEST_TIMEOUT = 3

# Appointment Service configuration
PORT = 5001
