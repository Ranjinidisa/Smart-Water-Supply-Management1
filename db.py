
import os
import mysql.connector
import streamlit as st


# --------------------------------------------------
# 1. DATABASE SETTINGS
# --------------------------------------------------

def _setting(key, default):

    # First check environment variables
    env_value = os.getenv(key)

    if env_value is not None:
        return env_value

    # Next check Streamlit secrets
    try:
        return st.secrets.get(key, default)

    except Exception:
        return default


DB_CONFIG = {
    "host": _setting("DB_HOST", "localhost"),
    "user": _setting("DB_USER", "root"),
    "password": _setting("DB_PASSWORD", "1234@siva"),
    "database": _setting("DB_NAME", "water_supply_db"),
    "port": int(_setting("DB_PORT", "3306")),
}


# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    return mysql.connector.connect(**DB_CONFIG)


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
