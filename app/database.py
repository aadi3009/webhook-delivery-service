import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "webhooks.db"


def get_db_connection():
    """
    Create and return a SQLite database connection.

    row_factory lets us access columns by name.
    Example: row["target_url"] instead of row[1].
    """
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    """
    Create all database tables if they do not already exist.
    This function is safe to run multiple times.
    """

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_url TEXT NOT NULL,
            secret TEXT,
            event_filter TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS deliveries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER NOT NULL,
            subscription_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            attempt_count INTEGER NOT NULL DEFAULT 0,
            next_attempt_at TEXT NOT NULL,
            last_status_code INTEGER,
            last_error TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,

            FOREIGN KEY (event_id) REFERENCES events(id),
            FOREIGN KEY (subscription_id) REFERENCES subscriptions(id)
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS delivery_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            delivery_id INTEGER NOT NULL,
            attempt_number INTEGER NOT NULL,
            status_code INTEGER,
            success INTEGER NOT NULL,
            error TEXT,
            attempted_at TEXT NOT NULL,

            FOREIGN KEY (delivery_id) REFERENCES deliveries(id)
        );
        """
    )

    connection.commit()
    connection.close()