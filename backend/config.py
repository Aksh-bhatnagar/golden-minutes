"""Settings read from the environment. Merge with your own config.py if it differs."""
import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "Golden Minutes")
APP_VERSION = os.getenv("APP_VERSION", "0.2.0")

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if o.strip()
]