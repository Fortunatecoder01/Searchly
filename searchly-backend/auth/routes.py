
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import uuid

from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile
)
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from data import database
from auth.email_codes import (
    initialize, configured,
    issue_code, consume_code
)


router = APIRouter(
    tags=["Authentication and accounts"]
)

DATA_DIR = Path(
    os.getenv(
        "SEARCHLY_DATA_DIR",
        str(Path.home() / ".local/share/searchly")
    )
).expanduser().resolve()

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True,
    mode=0o700
)

AUTH_DB = DATA_DIR / "accounts.db"

COOKIE_NAME = "searchly_session"
SESSION_LENGTH = 60 * 60 * 24 * 7
HASH_ITERATIONS = 600000

MAX_RESUME_SIZE = 10 * 1024 * 1024

SECURE_COOKIE = (
    os.getenv("SEARCHLY_INSECURE_COOKIE") != "1"
)

attempts = {}
attempts_lock = threading.Lock()


@contextmanager
def connect():

    connection = sqlite3.connect(
        AUTH_DB,
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    try:

        with connection:
            yield connection

    finally:
        connection.close()


def create_account_tables():

    with connect() as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at INTEGER NOT NULL,

                FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            )
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            sessions_user_index
            ON sessions(user_id)
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS resumes (
                user_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                content BLOB NOT NULL,
                analysis TEXT NOT NULL,
                saved_at TEXT NOT NULL,

                FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                user_id TEXT PRIMARY KEY,
                settings TEXT NOT NULL,

                FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            )
        """)


create_account_tables()
initialize(connect)


def hash_password(password, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()


def token_hash(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def public_user(user):

    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"]
    }


def account_path(user_id):

    # Only accept server-generated account identifiers.
    identifier = str(uuid.UUID(user_id))

    folder = DATA_DIR / "users" / identifier

    folder.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700
    )

    return folder / "searchly.db"


def clean_email(email):

    email = email.strip().lower()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):

        raise HTTPException(
            status_code=400,
            detail="Enter a valid email address."
        )

    return email


def check_attempts(request, email):

    now = time.monotonic()
    period = 15 * 60

    address = (
        request.client.host
        if request.client else "unknown"
    )

    keys = [
        (f"ip:{address}", 30),
        (f"email:{email}", 8)
    ]

    with attempts_lock:

        for key in list(attempts):

            if now - attempts[key][0] >= period:
                attempts.pop(key)

        for key, limit in keys:

            start, count = attempts.get(
                key, (now, 0)
            )

            if count >= limit:

                raise HTTPException(
                    status_code=429,
                    detail=(
                        "Too many authentication attempts. "
                        "Please try again later."
                    )
                )

        for key, limit in keys:

            start, count = attempts.get(
                key, (now, 0)
            )

            attempts[key] = (
                start, count + 1
            )


def start_session(user_id, request, response):

    token = secrets.token_urlsafe(32)

    now = int(time.time())

    old_token = request.cookies.get(
        COOKIE_NAME
    )

    with connect() as db:

        db.execute(
            "DELETE FROM sessions WHERE expires_at <= ?",
            (now,)
        )

        if old_token:

            db.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (token_hash(old_token),)
            )

        db.execute("""
            INSERT INTO sessions
            (token_hash, user_id, expires_at)
            VALUES (?, ?, ?)
        """, (
            token_hash(token),
            user_id,
            now + SESSION_LENGTH
        ))

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=SESSION_LENGTH,
        httponly=True,
        secure=SECURE_COOKIE,
        samesite="strict",
        path="/"
    )

    response.headers["Cache-Control"] = "no-store"


def find_session(token):

    if not token or len(token) > 200:
        return None

    with connect() as db:

        user = db.execute("""
            SELECT users.id, users.name, users.email
            FROM sessions
            JOIN users
            ON users.id = sessions.user_id
            WHERE sessions.token_hash = ?
            AND sessions.expires_at > ?
            AND users.email_verified = 1
        """, (
            token_hash(token),
            int(time.time())
        )).fetchone()

    return dict(user) if user else None


class AuthMiddleware:

    def __init__(self, app):

        self.app = app

    async def __call__(
        self,
        scope,
        receive,
        send
    ):

        if scope["type"] != "http":

            await self.app(
                scope, receive, send
            )

            return

        request = Request(scope)

        path = scope["path"]
        method = scope["method"]

        # Browser requests that change data must carry
        # our custom header. Cross-site HTML forms
        # cannot send this header.
        if method not in {
            "GET", "HEAD", "OPTIONS"
        }:

            if (
                request.headers.get(
                    "X-Searchly-Request"
                ) != "1"
                or request.headers.get(
                    "Sec-Fetch-Site"
                ) == "cross-site"
            ):

                response = JSONResponse(
                    status_code=403,
                    content={
                        "detail": "Invalid request origin."
                    }
                )

                await response(
                    scope, receive, send
                )

                return

        async def no_cache_send(message):

            if message["type"] == "http.response.start":

                headers = [
                    (key, value)
                    for key, value
                    in message.get("headers", [])
                    if key.lower() != b"cache-control"
                ]

                headers.append(
                    (b"cache-control", b"no-store")
                )

                message["headers"] = headers

            await send(message)

        public = {
            "/api/auth/register",
            "/api/auth/login",
            "/api/auth/request-code",
            "/api/auth/reset-password"
        }

        if path in public or method == "OPTIONS":

            await self.app(
                scope,
                receive,
                no_cache_send
            )

            return

        user = await run_in_threadpool(
            find_session,
            request.cookies.get(COOKIE_NAME)
        )

        if not user:

            response = JSONResponse(
                status_code=401,
                content={
                    "detail": "Please sign in."
                },
                headers={
                    "Cache-Control": "no-store"
                }
            )

            await response(
                scope, receive, send
            )

            return

        scope.setdefault("state", {})["user"] = user

        context = database.account_database.set(
            account_path(user["id"])
        )

        try:

            await self.app(
                scope,
                receive,
                no_cache_send
            )

        finally:

            database.account_database.reset(
                context
            )


class RegisterRequest(BaseModel):

    code: str = Field(min_length=6, max_length=6)

    name: str = Field(
        min_length=1,
        max_length=80
    )

    email: str = Field(
        max_length=254
    )

    password: str = Field(
        min_length=12,
        max_length=128
    )


class LoginRequest(BaseModel):

    code: str = Field(default="", max_length=6)

    email: str = Field(
        max_length=254
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )


@router.post("/api/auth/register")
def register(
    body: RegisterRequest,
    request: Request,
    response: Response
):

    name = body.name.strip()
    email = clean_email(body.email)

    if not name:

        raise HTTPException(
            status_code=400,
            detail="Enter your name."
        )

    check_attempts(request, email)

    if not configured():
        raise HTTPException(
            status_code=503,
            detail="Email verification is unavailable."
        )

    with connect() as db:

        db.execute("BEGIN IMMEDIATE")

        verified = consume_code(
            db, email, "verify", body.code
        )

    if not verified:
        raise HTTPException(
            status_code=400,
            detail="Incorrect or expired verification code."
        )

    identifier = str(uuid.uuid4())
    salt = secrets.token_hex(16)

    password = hash_password(
        body.password,
        salt
    )

    user = {
        "id": identifier,
        "name": name,
        "email": email
    }

    try:

        with connect() as db:

            db.execute("""
                INSERT INTO users
                (id, name, email, salt, password_hash, email_verified)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (
                identifier,
                name,
                email,
                salt,
                password
            ))

            context = database.account_database.set(
                account_path(identifier)
            )

            try:

                database.create_database()
                database.create_live_applications_table()

            finally:

                database.account_database.reset(
                    context
                )

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail=(
                "An account already exists "
                "with this email address."
            )
        )

    start_session(
        identifier,
        request,
        response
    )

    return {
        "user": user
    }


@router.post("/api/auth/login")
def login(
    body: LoginRequest,
    request: Request,
    response: Response
):

    email = clean_email(body.email)

    check_attempts(request, email)

    with connect() as db:

        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

    # Perform password hashing even when the
    # account does not exist.
    salt = (
        user["salt"]
        if user else "00" * 16
    )

    supplied_hash = hash_password(
        body.password,
        salt
    )

    expected_hash = (
        user["password_hash"]
        if user else "00" * 32
    )

    valid = hmac.compare_digest(
        supplied_hash,
        expected_hash
    )

    if not user or not valid:

        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    if not user["email_verified"]:

        if not body.code:
            raise HTTPException(
                status_code=403,
                detail="Please verify your email before signing in."
            )

        with connect() as db:

            db.execute("BEGIN IMMEDIATE")

            verified = consume_code(
                db, email, "verify", body.code
            )

            if verified:

                db.execute(
                    "UPDATE users SET email_verified = 1 "
                    "WHERE id = ?",
                    (user["id"],)
                )

                db.execute(
                    "DELETE FROM sessions WHERE user_id = ?",
                    (user["id"],)
                )

        if not verified:
            raise HTTPException(
                status_code=400,
                detail="Incorrect or expired verification code."
            )

    start_session(
        user["id"],
        request,
        response
    )

    return {
        "user": public_user(user)
    }


@router.get("/api/auth/me")
def me(request: Request):

    return {
        "user": request.state.user
    }


@router.post("/api/auth/logout")
def logout(
    request: Request,
    response: Response
):

    token = request.cookies.get(
        COOKIE_NAME
    )

    if token:

        with connect() as db:

            db.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (token_hash(token),)
            )

    response.delete_cookie(
        COOKIE_NAME,
        path="/",
        secure=SECURE_COOKIE,
        httponly=True,
        samesite="strict"
    )

    return {
        "message": "Signed out."
    }


# Account-specific resume storage

@router.get("/api/account/resume")
def load_resume(request: Request):

    with connect() as db:

        row = db.execute("""
            SELECT * FROM resumes
            WHERE user_id = ?
        """, (
            request.state.user["id"],
        )).fetchone()

    if not row:

        return {
            "resume": None
        }

    return {
        "resume": {
            "filename": row["filename"],
            "mime_type": row["mime_type"],
            "content": base64.b64encode(
                row["content"]
            ).decode("ascii"),
            "analysis": json.loads(row["analysis"]),
            "savedAt": row["saved_at"]
        }
    }


@router.put("/api/account/resume")
def save_resume(
    request: Request,
    resume: UploadFile = File(...),
    analysis: str = Form(...)
):

    if len(analysis.encode("utf-8")) > 512000:

        raise HTTPException(
            status_code=413,
            detail="Resume analysis is too large."
        )

    try:

        result = json.loads(analysis)

        if not isinstance(result, dict):
            raise ValueError()

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid resume analysis."
        )

    filename = Path(
        (resume.filename or "resume").replace("\\", "/")
    ).name[:200]

    if Path(filename).suffix.lower() not in {
        ".pdf", ".docx", ".txt"
    }:

        raise HTTPException(
            status_code=400,
            detail="Upload a PDF, DOCX or TXT resume."
        )

    content = resume.file.read(
        MAX_RESUME_SIZE + 1
    )

    if not content or len(content) > MAX_RESUME_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Resume must be between 1 byte and 10 MB."
        )

    saved_at = str(
        int(time.time() * 1000)
    )

    with connect() as db:

        db.execute("""
            INSERT INTO resumes
            (
                user_id, filename, mime_type,
                content, analysis, saved_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                filename = excluded.filename,
                mime_type = excluded.mime_type,
                content = excluded.content,
                analysis = excluded.analysis,
                saved_at = excluded.saved_at
        """, (
            request.state.user["id"],
            filename,
            resume.content_type
            or "application/octet-stream",
            content,
            json.dumps(result),
            saved_at
        ))

    return {
        "filename": filename,
        "savedAt": saved_at
    }


@router.delete("/api/account/resume")
def delete_resume(request: Request):

    with connect() as db:

        db.execute(
            "DELETE FROM resumes WHERE user_id = ?",
            (request.state.user["id"],)
        )

    return {
        "message": "Resume removed."
    }


# Account-specific career preferences

class Preferences(BaseModel):

    location: str = Field(
        default="",
        max_length=100
    )

    miles: Literal[
        0, 5, 10, 25, 50, 100
    ] = 25

    salary_min: int = Field(
        default=0,
        ge=0,
        le=1000000
    )

    work_mode: Literal[
        "all",
        "Remote",
        "Hybrid",
        "On-site"
    ] = "all"

    career_level: Literal[
        "graduate",
        "internship",
        "experienced",
        "all"
    ] = "graduate"


@router.get("/api/account/preferences")
def get_preferences(request: Request):

    with connect() as db:

        row = db.execute(
            "SELECT settings FROM preferences WHERE user_id = ?",
            (request.state.user["id"],)
        ).fetchone()

    if row:

        return json.loads(
            row["settings"]
        )

    return Preferences().model_dump()


@router.put("/api/account/preferences")
def save_preferences(
    body: Preferences,
    request: Request
):

    settings = body.model_dump()

    with connect() as db:

        db.execute("""
            INSERT INTO preferences
            (user_id, settings)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                settings = excluded.settings
        """, (
            request.state.user["id"],
            json.dumps(settings)
        ))

    return settings


class CodeRequest(BaseModel):

    email: str = Field(max_length=254)
    purpose: Literal["verify", "reset"]


class ResetPasswordRequest(BaseModel):

    email: str = Field(max_length=254)
    code: str = Field(min_length=6, max_length=6)
    password: str = Field(min_length=12, max_length=128)


@router.post("/api/auth/request-code")
def request_email_code(
    body: CodeRequest,
    request: Request
):

    email = clean_email(body.email)

    check_attempts(request, email)

    if not configured():
        raise HTTPException(
            status_code=503,
            detail="Email verification is unavailable."
        )

    with connect() as db:

        user = db.execute(
            "SELECT email_verified FROM users "
            "WHERE email = ?",
            (email,)
        ).fetchone()

    message = {
        "message": (
            "If this email is eligible, "
            "a code will be sent. "
            "Check your inbox and spam folder."
        )
    }

    if body.purpose == "reset":

        if not user or not user["email_verified"]:
            return message

    elif user and user["email_verified"]:

        return message

    result = issue_code(
        connect, email, body.purpose
    )

    if result == "unavailable":

        if body.purpose == "reset":
            return message

        raise HTTPException(
            status_code=503,
            detail="Unable to send email. Try again later."
        )

    return message


@router.post("/api/auth/reset-password")
def reset_password(
    body: ResetPasswordRequest,
    request: Request
):

    email = clean_email(body.email)

    check_attempts(request, email)

    salt = secrets.token_hex(16)

    password = hash_password(
        body.password,
        salt
    )

    valid = False

    with connect() as db:

        db.execute("BEGIN IMMEDIATE")

        user = db.execute(
            "SELECT id, email_verified FROM users "
            "WHERE email = ?",
            (email,)
        ).fetchone()

        if user and user["email_verified"]:

            valid = consume_code(
                db, email, "reset", body.code
            )

        if valid:

            db.execute(
                "UPDATE users "
                "SET salt = ?, password_hash = ? "
                "WHERE id = ?",
                (salt, password, user["id"])
            )

            db.execute(
                "DELETE FROM sessions WHERE user_id = ?",
                (user["id"],)
            )

    if not valid:

        raise HTTPException(
            status_code=400,
            detail="Incorrect or expired reset code."
        )

    return {
        "message": (
            "Password updated. "
            "Sign in using your new password."
        )
    }
