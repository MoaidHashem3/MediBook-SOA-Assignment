
import os

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": os.getenv("DB_PASSWORD", ""),
    "database": "clinic_system"
}
