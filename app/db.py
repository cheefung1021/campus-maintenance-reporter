"""MySQL access. One connection per request, closed when the request ends."""
import pymysql
from flask import g

from . import config


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


def connect():
    return pymysql.connect(
        **config.DB,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        connect_timeout=5,
        # Dates come back in UTC on every server; pages convert them to Malaysia time.
        init_command="SET time_zone = '+00:00'",
    )


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query(sql, params=()):
    """Runs a SELECT and returns a list of rows (dicts)."""
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def execute(sql, params=()):
    """Runs an INSERT/UPDATE/DELETE and returns the cursor (for lastrowid / rowcount)."""
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return cur
