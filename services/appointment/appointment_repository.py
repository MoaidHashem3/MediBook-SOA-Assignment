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


# ---------------------------------------------------------------------------
# Added By Aseel
# ---------------------------------------------------------------------------
ALLOWED_STATUSES = ("CONFIRMED", "CANCELLED", "COMPLETED")


def update_appointment_status(appointment_id, new_status):
    """Set the appointment's status.

    Used by: booking compensation (-> CANCELLED), cancel (-> CANCELLED) and
    complete (-> COMPLETED). Returns the updated row, or None if there is no
    appointment with this id. Whether the change is ALLOWED (for example only
    a CONFIRMED appointment may be cancelled) is checked by the caller.
    """
    if new_status not in ALLOWED_STATUSES:
        raise ValueError("Invalid appointment status: %r" % (new_status,))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s",
            (new_status, appointment_id)
        )
        connection.commit()

        # Read the row back instead of trusting cursor.rowcount: rowcount is 0
        # when the status was already the same, which is not "not found".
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

# ---------------------------------------------------------------------------
# Added for Phase 3
# ---------------------------------------------------------------------------


def change_status_if_confirmed(appointment_id, new_status):
    """Atomically move a CONFIRMED appointment to CANCELLED or COMPLETED.

    Returns True if this call made the change, False if the appointment does
    not exist or is no longer CONFIRMED. Used by cancel and complete, so two
    requests for the same appointment can never both succeed.
    """
    if new_status not in ("CANCELLED", "COMPLETED"):
        raise ValueError("Invalid new status: %r" % (new_status,))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "UPDATE appointments SET status = %s "
            "WHERE appointment_id = %s AND status = 'CONFIRMED'",
            (new_status, appointment_id)
        )
        connection.commit()
        return cursor.rowcount == 1

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_appointments_by_doctor(doctor_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM appointments WHERE doctor_id = %s",
            (doctor_id,)
        )
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()
