
from datetime import date, datetime, timedelta
from decimal import Decimal

import mysql.connector


# Team configuration
TEAM_NUMBER = 26
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER

LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT = 10


# Database configuration
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": "YOUR_ACTUAL_PASSWORD",
    "database": "clinic_system",
}


# Other microservices
DOCTOR_SERVICE_URL = "http://localhost:5002"
BILLING_SERVICE_URL = "http://localhost:5003"
PATIENT_SERVICE_URL = "http://localhost:5004"
NOTIFICATION_SERVICE_URL = "http://localhost:5005"

REQUEST_TIMEOUT = 3


# Appointment Service configuration
PORT = 5001


# Database connection helper
def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# JSON serialization helper
def serialize_value(val):
    if isinstance(val, datetime):
        return val.isoformat()

    if isinstance(val, date):
        return val.isoformat()

    if isinstance(val, Decimal):
        return float(val)

    if isinstance(val, timedelta):
        return (datetime.min + val).strftime("%H:%M")

    return val
