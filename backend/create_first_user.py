import argparse

from . import crud, models, schemas
from .database import SessionLocal, engine


def main():
    """
    Creates the first user for the application from the command line.
    """
    models.Base.metadata.create_all(bind=engine)

    parser = argparse.ArgumentParser(
        description="Create the first administrative user."
    )
    parser.add_argument("username", type=str, help="The username for the first user.")
    parser.add_argument("password", type=str, help="The password for the first user.")
    args = parser.parse_args()

    db = SessionLocal()

    # Check if a user with this username already exists
    db_user = crud.get_user_by_username(db, username=args.username)
    if db_user:
        print(f"Error: User with username '{args.username}' already exists.")
        db.close()
        return

    # Create the new user
    user_in = schemas.UserCreate(username=args.username, password=args.password)
    user = crud.create_user(db=db, user=user_in)

    print(f"Successfully created user with username: {user.username}")

    db.close()


if __name__ == "__main__":
    main()
