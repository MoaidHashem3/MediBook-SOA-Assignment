import os
from pathlib import Path
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Config:
    TEAM_NUMBER = 26

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "clinic_user")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "clinic_system")

    DOCTOR_SERVICE_URL = os.getenv(
        "DOCTOR_SERVICE_URL", "http://127.0.0.1:5002"
    )

    PATIENT_SERVICE_URL = os.getenv(
        "PATIENT_SERVICE_URL", "http://127.0.0.1:5004"
    )

    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "3"))


    PORT = 5003
