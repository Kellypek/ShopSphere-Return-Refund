from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_db


class User(UserMixin):
    def __init__(
        self, user_id, name, email, password_hash,
        role, google_id=None
    ):
        self.id = user_id
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self.google_id = google_id

    @staticmethod
    def from_row(user):
        if user is None:
            return None

        return User(
            user["id"],
            user["name"],
            user["email"],
            user["password_hash"],
            user["role"],
            user["google_id"]
        )

    @staticmethod
    def get_by_id(user_id):
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()
        return User.from_row(user)

    @staticmethod
    def get_by_email(email):
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()
        return User.from_row(user)

    @staticmethod
    def get_by_google_id(google_id):
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE google_id = ?",
            (google_id,)
        ).fetchone()
        return User.from_row(user)

    @staticmethod
    def create(name, email, password, role="customer"):
        db = get_db()
        password_hash = generate_password_hash(password)

        cursor = db.execute(
            """
            INSERT INTO users
            (name, email, password_hash, role)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, password_hash, role)
        )

        db.commit()
        return User.get_by_id(cursor.lastrowid)

    @staticmethod
    def create_google_user(name, email, google_id):
        db = get_db()

        cursor = db.execute(
            """
            INSERT INTO users
            (name, email, password_hash, role, google_id)
            VALUES (?, ?, ?, 'customer', ?)
            """,
            (name, email, "", google_id)
        )

        db.commit()
        return User.get_by_id(cursor.lastrowid)

    def check_password(self, password):
        if not self.password_hash:
            return False

        return check_password_hash(self.password_hash, password)

    @staticmethod
    def set_password(user_id, password):
        db = get_db()

        password_hash = generate_password_hash(password)

        db.execute(
            """
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
            """,
            (password_hash, user_id)
        )

        db.commit()
