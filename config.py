
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "shopsphere-development-key")
    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")

    DATABASE = os.path.join(BASE_DIR, "instance", "shopsphere.db")
    RETURN_WINDOW_DAYS = 30
