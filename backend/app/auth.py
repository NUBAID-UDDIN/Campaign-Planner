"""Demo sign-in: seeded users and signed, expiring tokens. The role never comes from the client."""
import hashlib
import hmac
import os
import secrets
import time

from fastapi import Header, HTTPException

SECRET = (os.getenv("SECRET_KEY") or secrets.token_hex(32)).encode()
PASSWORD = "demo1234"  # shared demo password for fictional accounts
USERS = {"maya@example.edu": "marketing", "adam@example.edu": "advisor"}


def _sign(text: str) -> str:
    return hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()


def login(email: str, password: str) -> dict:
    if email not in USERS or not hmac.compare_digest(password.encode(), PASSWORD.encode()):
        raise HTTPException(401, "Wrong email or password")
    body = f"{email}|{int(time.time()) + 8 * 3600}"
    return {"token": f"{body}|{_sign(body)}", "email": email, "role": USERS[email]}


def marketing_user(authorization: str = Header(default="")) -> str:
    body, _, signature = authorization.removeprefix("Bearer ").rpartition("|")
    if not body or not hmac.compare_digest(signature.encode(), _sign(body).encode()):
        raise HTTPException(401, "Please sign in")
    email, expires = body.split("|")
    if int(expires) < time.time() or email not in USERS:
        raise HTTPException(401, "Session expired")
    if USERS[email] != "marketing":
        raise HTTPException(403, "Admissions advisors cannot use the campaign planner")
    return email
