
import os
from pathlib import Path

import mysql.connector
import streamlit as st


# --------------------------------------------------
# 1. DATABASE SETTINGS
# --------------------------------------------------

def _setting(key, default=""):
    env_value = os.getenv(key)

    if env_value is not None:
        return env_value

    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


DB_CONFIG = {
    "host": _setting("DB_HOST"),
    "user": _setting("DB_USER"),
    "password": _setting("DB_PASSWORD"),
    "database": _setting("DB_NAME"),
    "port": int(_setting("DB_PORT", "4000")),
}

# TiDB Cloud CA certificate
CA_FILE = Path(__file__).with_name("tidb-ca.pem")


# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    if not all([
        DB_CONFIG["host"],
        DB_CONFIG["user"],
        DB_CONFIG["password"],
        DB_CONFIG["database"]
    ]):
        raise ValueError(
            "Database settings are missing. "
            "Please check Streamlit Secrets."
        )

    if not CA_FILE.exists():
        raise FileNotFoundError(
            "TiDB CA certificate file tidb-ca.pem not found."
        )

    return mysql.connector.connect(
        **DB_CONFIG,
        ssl_ca=str(CA_FILE),
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )


# --------------------------------------------------
# 3. FETCH ALL RECORDS
# --------------------------------------------------

def fetch_all(sql, params=()):

    conn = get_connection()
    cur = None

    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()

    finally:
        if cur is not None:
            cur.close()
        conn.close()


# --------------------------------------------------
# 4. FETCH ONE RECORD
# --------------------------------------------------

def fetch_one(sql, params=()):

    rows = fetch_all(sql, params)

    if rows:
        return rows[0]

    return None


# --------------------------------------------------
# 5. INSERT / UPDATE / DELETE
# --------------------------------------------------

def execute(sql, params=()):

    conn = get_connection()
    cur = None

    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()

        return cur.lastrowid

    except Exception:
        conn.rollback()
        raise

    finally:
        if cur is not None:
            cur.close()
        conn.close()


# --------------------------------------------------
# 6. NOTIFICATION
# --------------------------------------------------

def notify(user_id, message):

    sql = """
        INSERT INTO notifications
        (user_id, message)
        VALUES (%s, %s)
    """

    return execute(sql, (user_id, message))

