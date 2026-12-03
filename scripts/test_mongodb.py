
import sys
from pathlib import Path

# Add the project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.mongodb import connect_to_mongodb, close_mongodb


try:
    db = connect_to_mongodb()

    print("MongoDB connection successful!")
    print("Database:", db.name)
    print("Ping:", db.client.admin.command("ping")["ok"])

except Exception as exc:
    print("MongoDB connection failed.")
    print(f"Error type: {type(exc).__name__}")
    print(f"Error details: {exc}")
    raise

finally:
    close_mongodb()
