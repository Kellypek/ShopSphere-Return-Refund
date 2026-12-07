
import os
import sqlite3

from flask import current_app, g


def get_db():
    """Get a database connection for the current request."""

    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):
    """Close the database connection."""

    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    """Create and upgrade all application database tables."""

    database_path = current_app.config["DATABASE"]

    database_directory = os.path.dirname(database_path)

    if database_directory:
        os.makedirs(database_directory, exist_ok=True)

    db = sqlite3.connect(database_path)
    db.execute("PRAGMA foreign_keys = ON")

    db.executescript("""

        -- =====================================
        -- USERS
        -- =====================================

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
                CHECK(role IN ('customer', 'admin')),
            google_id TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );


        -- =====================================
        -- PRODUCTS
        -- =====================================

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL CHECK(price >= 0),
            image_url TEXT,
            is_active INTEGER NOT NULL DEFAULT 1
                CHECK(is_active IN (0, 1)),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );


        -- =====================================
        -- ORDERS
        -- =====================================

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            order_number TEXT NOT NULL UNIQUE,
            order_date TIMESTAMP NOT NULL,
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            status TEXT NOT NULL DEFAULT 'completed',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
        );


        -- =====================================
        -- ORDER ITEMS
        -- =====================================

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price >= 0),

            FOREIGN KEY (order_id)
                REFERENCES orders(id) ON DELETE CASCADE,

            FOREIGN KEY (product_id)
                REFERENCES products(id)
        );


        -- =====================================
        -- RETURN REQUESTS
        -- =====================================

        CREATE TABLE IF NOT EXISTS return_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            admin_note TEXT,
            requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reviewed_at TIMESTAMP,

            FOREIGN KEY (order_id)
                REFERENCES orders(id),

            FOREIGN KEY (user_id)
                REFERENCES users(id)
        );
 
        CREATE TABLE IF NOT EXISTS return_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            return_request_id INTEGER NOT NULL,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (return_request_id)
                REFERENCES return_requests(id)
        );


        -- =====================================
        -- REFUNDS
        -- =====================================

        CREATE TABLE IF NOT EXISTS refunds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            return_request_id INTEGER NOT NULL UNIQUE,
            amount REAL NOT NULL CHECK(amount > 0),
            status TEXT NOT NULL DEFAULT 'pending',
            reference_number TEXT UNIQUE,
            processed_at TIMESTAMP,

            FOREIGN KEY (return_request_id)
                REFERENCES return_requests(id)
        );


        -- =====================================
        -- INDEXES
        -- =====================================

        CREATE INDEX IF NOT EXISTS idx_orders_user_id
        ON orders(user_id);

        CREATE INDEX IF NOT EXISTS idx_order_items_order_id
        ON order_items(order_id);

        CREATE INDEX IF NOT EXISTS idx_return_requests_user_id
        ON return_requests(user_id);

        CREATE INDEX IF NOT EXISTS idx_refunds_return_request_id
        ON refunds(return_request_id);

    """)

    # =====================================
    # DATABASE MIGRATION
    # =====================================

    columns = db.execute(
        "PRAGMA table_info(users)"
    ).fetchall()

    column_names = [column[1] for column in columns]

    if "google_id" not in column_names:
        db.execute(
            "ALTER TABLE users ADD COLUMN google_id TEXT"
        )

    db.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_google_id
        ON users(google_id)
    """)

    db.commit()
    db.close()
