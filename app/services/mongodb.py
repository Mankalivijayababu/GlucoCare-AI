
import os
import certifi

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.server_api import ServerApi

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DATABASE = os.getenv(
    "MONGODB_DATABASE",
    "type1_diabetes",
)

client = None
db = None


def connect_to_mongodb():
    global client, db

    if not MONGODB_URI:
        raise RuntimeError(
            "MONGODB_URI is missing from the project-root .env file."
        )

    client = MongoClient(
        MONGODB_URI,
        server_api=ServerApi("1"),
        tls=True,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=15000,
        connectTimeoutMS=15000,
        maxPoolSize=10,
    )

    try:
        client.admin.command("ping")
        db = client[MONGODB_DATABASE]
        print("MongoDB Atlas connected successfully!")
        return db

    except Exception:
        client.close()
        client = None
        db = None
        raise


def get_database():
    if db is None:
        raise RuntimeError("MongoDB is not connected.")
    return db


def close_mongodb():
    global client, db

    if client is not None:
        client.close()

    client = None
    db = None
