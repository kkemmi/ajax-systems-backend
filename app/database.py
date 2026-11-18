"""Робота з MySQL через PyMySQL.

Одне підключення на HTTP-запит (зберігається у flask.g і закривається після запиту).
Усі DAO користуються лише трьома функціями: query_all, query_one, execute.
Параметри завжди передаються окремо від SQL (%s), це захищає від SQL-ін'єкцій.
"""
from flask import current_app, g


def _connect():
    import pymysql
    from pymysql.cursors import DictCursor
    ds = current_app.config["DATASOURCE"]
    return pymysql.connect(
        host=ds["host"], port=int(ds.get("port", 3306)),
        user=ds["user"], password=str(ds["password"]),
        database=ds["database"], charset=ds.get("charset", "utf8mb4"),
        cursorclass=DictCursor, autocommit=True,
    )


def get_connection():
    if "db" not in g:
        g.db = _connect()
    return g.db


def close_connection(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query_all(sql, params=()):
    """SELECT: повертає список словників."""
    with get_connection().cursor() as cur:
        cur.execute(sql, params)
        return list(cur.fetchall())


def query_one(sql, params=()):
    """SELECT: повертає один словник або None."""
    with get_connection().cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute(sql, params=()):
    """INSERT / UPDATE / DELETE: повертає (lastrowid, rowcount)."""
    with get_connection().cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid, cur.rowcount
