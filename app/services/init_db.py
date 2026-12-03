
from app.services.mongodb import connect_to_mongodb, close_mongodb


def initialize_database():
    db = connect_to_mongodb()

    # One account per normalized email address.
    db.users.create_index("email", unique=True)

    print("User email index created successfully.")
    print("Database:", db.name)


if __name__ == "__main__":
    try:
        initialize_database()
    finally:
        close_mongodb()
