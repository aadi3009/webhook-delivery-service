from datetime import datetime, UTC
import json

from app.database import get_db_connection


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def create_subscription(target_url: str, secret: str | None, event_filter: str):
    connection = get_db_connection()
    cursor = connection.cursor()

    created_at = utc_now_iso()

    cursor.execute(
        """
        INSERT INTO subscriptions (target_url, secret, event_filter, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (target_url, secret, event_filter, created_at),
    )

    connection.commit()
    subscription_id = cursor.lastrowid

    cursor.execute(
        """
        SELECT id, target_url, secret, event_filter, created_at
        FROM subscriptions
        WHERE id = ?
        """,
        (subscription_id,),
    )

    subscription = cursor.fetchone()
    connection.close()

    return dict(subscription)


def list_subscriptions():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, target_url, secret, event_filter, created_at
        FROM subscriptions
        ORDER BY id DESC
        """
    )

    subscriptions = cursor.fetchall()
    connection.close()

    return [dict(row) for row in subscriptions]

def create_event(event_type: str, payload: dict):
    connection = get_db_connection()
    cursor = connection.cursor()

    created_at = utc_now_iso()
    payload_json = json.dumps(payload)

    cursor.execute(
        """
        INSERT INTO events (event_type, payload, created_at)
        VALUES (?, ?, ?)
        """,
        (event_type, payload_json, created_at),
    )

    connection.commit()
    event_id = cursor.lastrowid

    cursor.execute(
        """
        SELECT id, event_type, payload, created_at
        FROM events
        WHERE id = ?
        """,
        (event_id,),
    )

    event = dict(cursor.fetchone())
    connection.close()

    event["payload"] = json.loads(event["payload"])
    return event


def create_delivery(event_id: int, subscription_id: int):
    connection = get_db_connection()
    cursor = connection.cursor()

    now = utc_now_iso()

    cursor.execute(
        """
        INSERT INTO deliveries (
            event_id,
            subscription_id,
            status,
            attempt_count,
            next_attempt_at,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            event_id,
            subscription_id,
            "pending",
            0,
            now,
            now,
            now,
        ),
    )

    connection.commit()
    delivery_id = cursor.lastrowid

    cursor.execute(
        """
        SELECT id, event_id, subscription_id, status, attempt_count,
               next_attempt_at, last_status_code, last_error,
               created_at, updated_at
        FROM deliveries
        WHERE id = ?
        """,
        (delivery_id,),
    )

    delivery = cursor.fetchone()
    connection.close()

    return dict(delivery)


def list_events():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, event_type, payload, created_at
        FROM events
        ORDER BY id DESC
        LIMIT 50
        """
    )

    events = cursor.fetchall()
    connection.close()

    result = []
    for row in events:
        event = dict(row)
        event["payload"] = json.loads(event["payload"])
        result.append(event)

    return result


def get_event(event_id: int):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, event_type, payload, created_at
        FROM events
        WHERE id = ?
        """,
        (event_id,),
    )

    event_row = cursor.fetchone()
    connection.close()

    if event_row is None:
        return None

    event = dict(event_row)
    event["payload"] = json.loads(event["payload"])

    return event


def get_deliveries_for_event(event_id: int):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            deliveries.id,
            deliveries.event_id,
            deliveries.subscription_id,
            deliveries.status,
            deliveries.attempt_count,
            deliveries.next_attempt_at,
            deliveries.last_status_code,
            deliveries.last_error,
            deliveries.created_at,
            deliveries.updated_at,
            subscriptions.target_url,
            subscriptions.event_filter
        FROM deliveries
        JOIN subscriptions
            ON deliveries.subscription_id = subscriptions.id
        WHERE deliveries.event_id = ?
        ORDER BY deliveries.id ASC
        """,
        (event_id,),
    )

    deliveries = cursor.fetchall()
    connection.close()

    return [dict(row) for row in deliveries]


from datetime import timedelta


def get_due_deliveries(limit: int = 10):
    connection = get_db_connection()
    cursor = connection.cursor()

    now = utc_now_iso()

    cursor.execute(
        """
        SELECT
            deliveries.id,
            deliveries.event_id,
            deliveries.subscription_id,
            deliveries.status,
            deliveries.attempt_count,
            deliveries.next_attempt_at,
            deliveries.last_status_code,
            deliveries.last_error,
            deliveries.created_at,
            deliveries.updated_at
        FROM deliveries
        WHERE status IN ('pending', 'retrying')
          AND next_attempt_at <= ?
        ORDER BY next_attempt_at ASC
        LIMIT ?
        """,
        (now, limit),
    )

    deliveries = cursor.fetchall()
    connection.close()

    return [dict(row) for row in deliveries]


def get_delivery_context(delivery_id: int):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            deliveries.id AS delivery_id,
            deliveries.event_id,
            deliveries.subscription_id,
            deliveries.status,
            deliveries.attempt_count,
            events.event_type,
            events.payload,
            subscriptions.target_url,
            subscriptions.secret,
            subscriptions.event_filter
        FROM deliveries
        JOIN events
            ON deliveries.event_id = events.id
        JOIN subscriptions
            ON deliveries.subscription_id = subscriptions.id
        WHERE deliveries.id = ?
        """,
        (delivery_id,),
    )

    row = cursor.fetchone()
    connection.close()

    if row is None:
        return None

    result = dict(row)
    result["payload"] = json.loads(result["payload"])
    return result


def mark_delivery_in_progress(delivery_id: int) -> bool:
    connection = get_db_connection()
    cursor = connection.cursor()

    now = utc_now_iso()

    cursor.execute(
        """
        UPDATE deliveries
        SET status = ?, updated_at = ?
        WHERE id = ?
          AND status IN ('pending', 'retrying')
        """,
        ("in_progress", now, delivery_id),
    )

    updated_rows = cursor.rowcount

    connection.commit()
    connection.close()

    return updated_rows == 1

def record_delivery_attempt(
    delivery_id: int,
    attempt_number: int,
    status_code: int | None,
    success: bool,
    error: str | None,
):
    connection = get_db_connection()
    cursor = connection.cursor()

    attempted_at = utc_now_iso()

    cursor.execute(
        """
        INSERT INTO delivery_attempts (
            delivery_id,
            attempt_number,
            status_code,
            success,
            error,
            attempted_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            delivery_id,
            attempt_number,
            status_code,
            1 if success else 0,
            error,
            attempted_at,
        ),
    )

    connection.commit()
    connection.close()


def mark_delivery_delivered(
    delivery_id: int,
    attempt_count: int,
    status_code: int | None,
):
    connection = get_db_connection()
    cursor = connection.cursor()

    now = utc_now_iso()

    cursor.execute(
        """
        UPDATE deliveries
        SET status = ?,
            attempt_count = ?,
            last_status_code = ?,
            last_error = NULL,
            updated_at = ?
        WHERE id = ?
        """,
        ("delivered", attempt_count, status_code, now, delivery_id),
    )

    connection.commit()
    connection.close()


def mark_delivery_failed(
    delivery_id: int,
    attempt_count: int,
    status_code: int | None,
    error: str | None,
):
    connection = get_db_connection()
    cursor = connection.cursor()

    now = utc_now_iso()

    cursor.execute(
        """
        UPDATE deliveries
        SET status = ?,
            attempt_count = ?,
            last_status_code = ?,
            last_error = ?,
            updated_at = ?
        WHERE id = ?
        """,
        ("failed", attempt_count, status_code, error, now, delivery_id),
    )

    connection.commit()
    connection.close()


def schedule_delivery_retry(
    delivery_id: int,
    attempt_count: int,
    status_code: int | None,
    error: str | None,
    backoff_seconds: int,
):
    connection = get_db_connection()
    cursor = connection.cursor()

    now_datetime = datetime.now(UTC)
    next_attempt_at = (now_datetime + timedelta(seconds=backoff_seconds)).isoformat()
    updated_at = now_datetime.isoformat()

    cursor.execute(
        """
        UPDATE deliveries
        SET status = ?,
            attempt_count = ?,
            next_attempt_at = ?,
            last_status_code = ?,
            last_error = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            "retrying",
            attempt_count,
            next_attempt_at,
            status_code,
            error,
            updated_at,
            delivery_id,
        ),
    )

    connection.commit()
    connection.close()

def get_delivery_attempts_for_event(event_id: int):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            delivery_attempts.id,
            delivery_attempts.delivery_id,
            delivery_attempts.attempt_number,
            delivery_attempts.status_code,
            delivery_attempts.success,
            delivery_attempts.error,
            delivery_attempts.attempted_at
        FROM delivery_attempts
        JOIN deliveries
            ON delivery_attempts.delivery_id = deliveries.id
        WHERE deliveries.event_id = ?
        ORDER BY delivery_attempts.delivery_id ASC,
                 delivery_attempts.attempt_number ASC
        """,
        (event_id,),
    )

    attempts = cursor.fetchall()
    connection.close()

    return [dict(row) for row in attempts]


def manually_retry_delivery(delivery_id: int):
    connection = get_db_connection()
    cursor = connection.cursor()

    now = utc_now_iso()

    cursor.execute(
        """
        UPDATE deliveries
        SET status = ?,
            next_attempt_at = ?,
            last_error = NULL,
            updated_at = ?
        WHERE id = ?
          AND status IN ('failed', 'retrying')
        """,
        ("pending", now, now, delivery_id),
    )

    updated_rows = cursor.rowcount

    connection.commit()
    connection.close()

    return updated_rows == 1