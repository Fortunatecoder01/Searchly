
import os
import json
import time
import hmac
import hashlib
import secrets
import logging

from urllib.request import Request, urlopen


logger = logging.getLogger(__name__)

CODE_LIFETIME = 600
RESEND_DELAY = 60
MAX_ATTEMPTS = 5
DAILY_EMAIL_LIMIT = 80


def initialize(connect):

    with connect() as db:

        columns = {
            row[1]
            for row in db.execute(
                "PRAGMA table_info(users)"
            )
        }

        if "email_verified" not in columns:

            db.execute("""
                ALTER TABLE users
                ADD COLUMN email_verified
                INTEGER NOT NULL DEFAULT 0
            """)

            # Require previous accounts to verify again.
            db.execute("DELETE FROM sessions")

        db.execute("""
            CREATE TABLE IF NOT EXISTS email_codes (
                email TEXT NOT NULL,
                purpose TEXT NOT NULL,
                digest TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                used INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(email, purpose)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS email_usage (
                day TEXT PRIMARY KEY,
                total INTEGER NOT NULL
            )
        """)


def configured():

    return all(
        os.getenv(key)
        for key in [
            "BREVO_API_KEY",
            "BREVO_SENDER_EMAIL",
            "SEARCHLY_EMAIL_CODE_SECRET"
        ]
    )


def code_digest(email, purpose, code):

    secret = os.environ[
        "SEARCHLY_EMAIL_CODE_SECRET"
    ].encode()

    value = f"{email}:{purpose}:{code}".encode()

    return hmac.new(
        secret,
        value,
        hashlib.sha256
    ).hexdigest()


def send_email(email, code, purpose):

    subject = (
        "Verify your Searchly account"
        if purpose == "verify"
        else "Reset your Searchly password"
    )

    message = (
        f"Your Searchly verification code is: {code}\n\n"
        "This code expires in 10 minutes.\n"
        "Do not share this code with anyone.\n\n"
        "If you did not request this code, "
        "you can ignore this email."
    )

    payload = {
        "sender": {
            "name": "Searchly",
            "email": os.environ["BREVO_SENDER_EMAIL"]
        },
        "to": [{"email": email}],
        "subject": subject,
        "textContent": message,
        "htmlContent": (
            "<h2>Searchly</h2>"
            f"<p>{subject}</p>"
            f"<h1>{code}</h1>"
            "<p>This code expires in 10 minutes.</p>"
            "<p>Do not share this code with anyone.</p>"
            "<p>If you did not request this code, "
            "you can ignore this email.</p>"
        )
    }

    request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode(),
        headers={
            "api-key": os.environ["BREVO_API_KEY"],
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        method="POST"
    )

    with urlopen(request, timeout=15) as response:

        if response.status not in {200, 201, 202}:
            raise RuntimeError("Email delivery failed")


def issue_code(connect, email, purpose):

    if not configured():
        return "unavailable"

    now = int(time.time())

    day = time.strftime(
        "%Y-%m-%d",
        time.gmtime(now)
    )

    code = f"{secrets.randbelow(1000000):06d}"

    with connect() as db:

        db.execute("BEGIN IMMEDIATE")

        previous = db.execute("""
            SELECT created_at FROM email_codes
            WHERE email = ? AND purpose = ?
        """, (email, purpose)).fetchone()

        if previous and (
            now - previous["created_at"] < RESEND_DELAY
        ):
            return "cooldown"

        usage = db.execute("""
            SELECT total FROM email_usage
            WHERE day = ?
        """, (day,)).fetchone()

        if usage and usage["total"] >= DAILY_EMAIL_LIMIT:
            return "limit"

        db.execute("""
            INSERT INTO email_usage(day, total)
            VALUES (?, 1)
            ON CONFLICT(day)
            DO UPDATE SET total = total + 1
        """, (day,))

        db.execute("""
            INSERT INTO email_codes (
                email, purpose, digest,
                created_at, expires_at,
                attempts, used
            )
            VALUES (?, ?, ?, ?, ?, 0, 0)

            ON CONFLICT(email, purpose)
            DO UPDATE SET
                digest = excluded.digest,
                created_at = excluded.created_at,
                expires_at = excluded.expires_at,
                attempts = 0,
                used = 0
        """, (
            email,
            purpose,
            code_digest(email, purpose, code),
            now,
            now + CODE_LIFETIME
        ))

    try:

        send_email(email, code, purpose)

    except Exception as error:

        logger.warning(
            "Email delivery failed: %s",
            type(error).__name__
        )

        return "unavailable"

    return "sent"


def consume_code(db, email, purpose, code):

    if not configured():
        return False

    if (
        len(code) != 6
        or not code.isascii()
        or not code.isdigit()
    ):
        return False

    record = db.execute("""
        SELECT * FROM email_codes
        WHERE email = ? AND purpose = ?
    """, (email, purpose)).fetchone()

    if not record:
        return False

    if (
        record["used"]
        or record["expires_at"] <= int(time.time())
        or record["attempts"] >= MAX_ATTEMPTS
    ):
        return False

    valid = hmac.compare_digest(
        record["digest"],
        code_digest(email, purpose, code)
    )

    db.execute("""
        UPDATE email_codes
        SET attempts = attempts + 1,
            used = ?
        WHERE email = ? AND purpose = ?
    """, (
        int(valid),
        email,
        purpose
    ))

    return valid
