import pymysql
from config import DB

def _conn():
    return pymysql.connect(**DB, cursorclass=pymysql.cursors.DictCursor, autocommit=True)

def query(sql, args=(), one=False):
    """SELECT: returns list of dicts (or one dict)."""
    conn = _conn()
    try:
        with conn.cursor() as c:
            c.execute(sql, args)
            rows = c.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        conn.close()

def execute(sql, args=()):
    """INSERT / UPDATE / DELETE: returns last inserted id."""
    conn = _conn()
    try:
        with conn.cursor() as c:
            c.execute(sql, args)
            return c.lastrowid
    finally:
        conn.close()
