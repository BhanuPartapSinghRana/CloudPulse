import argparse
import getpass
import hashlib
import os
import secrets
from collections import defaultdict, deque
from datetime import timedelta
from threading import Lock
from time import monotonic

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, select

from .config import Settings
from .db import Base, Login, User, database, now

hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_hex())
attempts = defaultdict(deque)
lock = Lock()
COOKIE = "cp_session"
ROLES = ("viewer", "analyst", "admin")


def set_user(db, name, password, role):
    if not name.strip() or len(name) > 80 or len(password) < 14 or role not in ROLES:
        raise ValueError("Provide a username, valid role and a password of at least 14 characters")
    db.merge(User(name=name, password_hash=hasher.hash(password), role=role))
    db.execute(delete(Login).where(Login.name == name))
    db.commit()


def bootstrap(db, cfg):
    name, password = os.getenv("ADMIN_USER"), os.getenv("ADMIN_PASSWORD")
    if name and password and not db.get(User, name):
        set_user(db, name, password, "admin")
    if cfg.mode == "live" and not db.scalar(select(User).filter_by(role="admin")):
        raise RuntimeError(
            "Create an admin with python -m app.auth or configure ADMIN_USER and ADMIN_PASSWORD"
        )


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def authenticate(db, request, response, name, password):
    key = request.client.host if request.client else "anonymous"
    with lock:
        queue = attempts[key]
        while queue and queue[0] < monotonic() - 60:
            queue.popleft()
        if len(queue) >= 10:
            raise HTTPException(429, "Too many sign-in attempts. Try again in one minute.")
        queue.append(monotonic())
    user = db.get(User, name)
    try:
        hasher.verify(user.password_hash if user else dummy, password)
    except VerificationError:
        raise HTTPException(401, "Invalid username or password")
    if not user:
        raise HTTPException(401, "Invalid username or password")
    token = secrets.token_urlsafe(40)
    db.execute(delete(Login).where(Login.expires <= now()))
    db.add(Login(digest=digest(token), name=name, expires=now() + timedelta(hours=8)))
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="strict",
        secure=request.app.state.cfg.secure,
        max_age=28800,
    )
    return {"name": user.name, "role": user.role}


def session(request: Request):
    with request.app.state.sessions() as db:
        yield db


def current(request: Request, db=Depends(session)):
    token = request.cookies.get(COOKIE)
    login = db.get(Login, digest(token)) if token else None
    if login and login.expires > now():
        user = db.get(User, login.name)
        if user:
            return {"name": user.name, "role": user.role}
    if request.app.state.cfg.mode == "demo":
        return {"name": "Demo Analyst", "role": "analyst"}
    raise HTTPException(401, "Sign in to continue")


def require(role):
    def check(user=Depends(current)):
        if ROLES.index(user["role"]) < ROLES.index(role):
            raise HTTPException(403, f"{role.title()} access required")
        return user

    return check


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    engine, sessions = database(Settings().database)
    Base.metadata.create_all(engine)
    with sessions() as db:
        set_user(db, args.name, getpass.getpass("New password: "), args.role)
