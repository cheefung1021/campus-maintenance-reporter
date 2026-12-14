"""Creates a staff account, or resets its password if the username already exists.

Usage: python scripts/create_staff.py <username> <password>
"""
import os
import sys

import bcrypt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import db  # noqa: E402


def main():
    if len(sys.argv) != 3:
        sys.exit("Usage: python scripts/create_staff.py <username> <password>")
    username, password = sys.argv[1], sys.argv[2]
    if len(password) < 8:
        sys.exit("Use a password of at least 8 characters.")
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()
    try:
        conn = db.connect()
    except Exception as exc:
        sys.exit(f"Could not connect to MySQL. Is it running, and are the DB_ settings in .env right? ({exc})")
    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO staff_users (username, password_hash) VALUES (%s, %s)
                   ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash)""",
                (username, password_hash),
            )
    finally:
        conn.close()
    print(f'Staff account "{username}" is ready.')


if __name__ == "__main__":
    main()
