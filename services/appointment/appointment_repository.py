
from db import get_db_connection


def create_appointment(patient_id, doctor_id, slot_id, reason):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        sql = """
            INSERT INTO appointments
            (patient_id, doctor_id, slot_id, reason, status)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(sql, (
            patient_id,
            doctor_id,
            slot_id,
            reason,
            "CONFIRMED"
        ))

        appointment_id = cursor.lastrowid
        connection.commit()

        # Retrieve the newly inserted appointment
        cursor.execute(
            "SELECT * FROM appointments WHERE appointment_id = %s",
            (appointment_id,)
        )

        return cursor.fetchone()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_appointment_by_id(appointment_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        sql = """
            SELECT *
            FROM appointments
            WHERE appointment_id = %s
        """

        cursor.execute(sql, (appointment_id,))
        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


def get_appointments_by_patient(patient_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        sql = """
            SELECT *
            FROM appointments
            WHERE patient_id = %s
            ORDER BY created_at DESC
        """

        cursor.execute(sql, (patient_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()
