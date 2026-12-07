
from app import app
from database import get_db
from models.user import User

ADMIN_NAME = "ShopSphere Admin"
ADMIN_EMAIL = "admin@shopsphere.com"
ADMIN_PASSWORD = "Admin@12345"

with app.app_context():
    db = get_db()

    existing_admin = User.get_by_email(ADMIN_EMAIL)

    if existing_admin:
        print("Admin account already exists.")
    else:
        cursor = db.execute("""
            INSERT INTO users (name, email, password_hash, role)
            VALUES (?, ?, ?, 'admin')
        """, (
            ADMIN_NAME,
            ADMIN_EMAIL,
            User.__module__ and __import__(
                "werkzeug.security",
                fromlist=["generate_password_hash"]
            ).generate_password_hash(ADMIN_PASSWORD)
        ))

        db.commit()
        print("Admin account created successfully!")
