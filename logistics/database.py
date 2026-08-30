import sqlite3

DATABASE_NAME = "farmora.db"


def get_connection():
    connection = sqlite3.connect(
        DATABASE_NAME,
        check_same_thread=False
    )

    connection.row_factory = sqlite3.Row

    return connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logistics (
            pickup_id INTEGER PRIMARY KEY AUTOINCREMENT,

            farmer_id TEXT NOT NULL,
            crop TEXT NOT NULL,
            quantity REAL NOT NULL,

            pickup_location TEXT NOT NULL,
            delivery_destination TEXT NOT NULL,

            vehicle_number TEXT,
            driver_name TEXT,
            driver_phone TEXT,

            status TEXT NOT NULL DEFAULT 'Pickup Requested',

            pickup_confirmed INTEGER DEFAULT 0,
            delivery_confirmed INTEGER DEFAULT 0,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()