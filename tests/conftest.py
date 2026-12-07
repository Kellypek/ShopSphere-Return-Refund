
import pytest

from app import create_app
from database import get_db, init_db


@pytest.fixture
def app(tmp_path):
    """Create a Flask application with an isolated test database."""

    test_database = tmp_path / "test_shopsphere.db"

    app = create_app()

    app.config.update(
        TESTING=True,
        DATABASE=str(test_database),
        SECRET_KEY="test-secret-key"
    )

    with app.app_context():
        init_db()

    yield app


@pytest.fixture
def client(app):
    """Provide a test client for sending HTTP requests."""

    return app.test_client()


@pytest.fixture
def runner(app):
    """Provide a CLI test runner."""

    return app.test_cli_runner()


@pytest.fixture
def database(app):
    """Provide access to the test database."""

    with app.app_context():
        yield get_db()


from models.user import User


@pytest.fixture
def customer(client):
    """Create and log in a test customer."""

    client.post(
        "/register",
        data={
            "name": "Test Customer",
            "email": "customer@example.com",
            "password": "password123",
            "confirm_password": "password123"
        }
    )

    client.post(
        "/login",
        data={
            "email": "customer@example.com",
            "password": "password123"
        }
    )

    with client.application.app_context():
        return User.get_by_email("customer@example.com")



@pytest.fixture
def admin(client):
    with client.application.app_context():
        User.create(
            "Test Admin",
            "admin@example.com",
            "password123",
            "admin"
        )

    # Ensure the previous customer session is logged out.
    client.get("/logout", follow_redirects=True)

    # Log in as admin.
    client.post("/login", data={
        "email": "admin@example.com",
        "password": "password123"
    })

    with client.application.app_context():
        return User.get_by_email("admin@example.com")


@pytest.fixture
def completed_order(database, customer):
    """Create a product and completed order for the test customer."""

    cursor = database.execute("""
        INSERT INTO products (
            product_name,
            category,
            description,
            price,
            image_url,
            is_active
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        "Test Product",
        "Day Use",
        "Product for automated testing",
        35.00,
        "images/day-use.jpg",
        1
    ))

    product_id = cursor.lastrowid

    cursor = database.execute("""
        INSERT INTO orders (
            user_id,
            order_number,
            order_date,
            total_amount,
            status
        )
        VALUES (?, ?, CURRENT_TIMESTAMP, ?, ?)
    """, (
        customer.id,
        "SS-TEST-001",
        35.00,
        "completed"
    ))

    order_id = cursor.lastrowid

    database.execute("""
        INSERT INTO order_items (
            order_id,
            product_id,
            quantity,
            unit_price
        )
        VALUES (?, ?, ?, ?)
    """, (
        order_id,
        product_id,
        1,
        35.00
    ))

    database.commit()

    return order_id
