"""Opt-in fictional records for a new, separate KERGA database."""

import argparse
from getpass import getpass
from pathlib import Path

from auth import AuthService
from config import DATABASE_PATH
from database import Database
from samples import PEOPLE
from validation import ValidationError, validate_account, validate_password


def main():
    parser = argparse.ArgumentParser(
        description="Create a separate database containing fictional KERGA records."
    )
    parser.add_argument("database", type=Path, help="path to a new, separate kerga-demo.db")
    args = parser.parse_args()
    path = args.database.resolve()
    if path == DATABASE_PATH.resolve() or path.exists():
        parser.error("Choose a new database path outside the default data directory.")
    full_name = input("Demonstration administrator full name: ")
    username = input("Demonstration administrator username: ")
    password = getpass("Demonstration administrator password: ")
    confirmation = getpass("Confirm password: ")
    try:
        validate_account(full_name, username)
        validate_password(password, confirmation)
    except ValidationError as error:
        parser.error(str(error))
    path.parent.mkdir(parents=True, exist_ok=True)
    # Claim the target exclusively so a concurrent invocation cannot overwrite it.
    path.touch(exist_ok=False)
    database = Database(path, demo=True)
    auth = AuthService(database)
    auth.setup_admin(full_name, username, password, confirmation)
    print(f"Created {len(PEOPLE)} fictional patient records in {path}.")


if __name__ == "__main__":
    main()
