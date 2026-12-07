
import os
import hashlib
import hmac

from db import fetch_one, execute


# --------------------------------------------------
# 1. PASSWORD HASHING
# --------------------------------------------------

def hash_password(password):

    salt = os.urandom(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        250000
    )

    return salt.hex() + "$" + digest.hex()


# --------------------------------------------------
# 2. PASSWORD VERIFICATION
# --------------------------------------------------

def verify_password(password, stored):

    try:

        salt_hex, digest_hex = stored.split("$", 1)

        salt = bytes.fromhex(salt_hex)

        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            250000
        )

        return hmac.compare_digest(
            digest.hex(),
            digest_hex
        )

    except (ValueError, TypeError, AttributeError):
        return False


# --------------------------------------------------
# 3. USER AUTHENTICATION
# --------------------------------------------------

def authenticate(username, password):

    user = fetch_one("""
        SELECT *
        FROM users
        WHERE username=%s
        AND is_active=1
    """, (username.strip(),))

    if user and verify_password(
        password,
        user["password_hash"]
    ):
        return user

    return None


# --------------------------------------------------
# 4. CREATE INITIAL ADMIN
# --------------------------------------------------

def create_initial_admin():

    admin = fetch_one("""
        SELECT user_id
        FROM users
        WHERE role='admin'
        LIMIT 1
    """)

    if not admin:

        execute("""
            INSERT INTO users
            (
                username,
                full_name,
                email,
                password_hash,
                role,
                is_active
            )
            VALUES (%s,%s,%s,%s,'admin',TRUE)
        """, (
            "admin",
            "System Administrator",
            "admin@example.com",
            hash_password("123456789")
        ))

        return True

    return False


# --------------------------------------------------
# 5. RESET EXISTING ADMIN PASSWORD
# --------------------------------------------------

def reset_admin_password():

    new_password = "123456789"

    admin = fetch_one("""
        SELECT user_id
        FROM users
        WHERE username=%s
    """, ("admin",))

    if admin:

        execute("""
            UPDATE users
            SET password_hash=%s,
                is_active=1
            WHERE username=%s
        """, (
            hash_password(new_password),
            "admin"
        ))

        return True

    return False

