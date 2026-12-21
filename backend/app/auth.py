import time
from secrets import token_urlsafe
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .config import SECRET
from .database import transaction
from .models import User, Cart, Conversation
from .schemas import Profile
from .services.guardrails import Problem, require

hasher = PasswordHasher()
security = HTTPBearer(auto_error=False)


def issue(uid):
    now = int(time.time())
    return {
        "token": jwt.encode(
            {"sub": uid, "iat": now, "exp": now + 86400, "iss": "twiggy-genie"},
            SECRET,
            algorithm="HS256",
        )
    }


def identify(token):
    try:
        return jwt.decode(
            token,
            SECRET,
            algorithms=["HS256"],
            issuer="twiggy-genie",
            options={"require": ["exp", "sub", "iat"]},
        )["sub"]
    except jwt.InvalidTokenError:
        raise Problem("unauthorized", "Valid bearer token required.", 401)


def bearer(value: HTTPAuthorizationCredentials | None = Depends(security)):
    require(value, "unauthorized", "Bearer token required.", 401)
    identify(value.credentials)
    return value.credentials


def uid(token=Depends(bearer)):
    return identify(token)


def profile(u):
    return {k: getattr(u, k) for k in Profile.model_fields} | {
        "email": u.email,
        "id": u.id,
        "using_city_centre": u.lat is None,
    }


def create(body, evaluation=False):
    fields = body.model_dump(exclude={"password", "email"})
    if evaluation:
        fields.update(name="Evaluation", address=f"{body.city} city centre (estimate)")
        email, hashed = f"{token_urlsafe(18)}@eval.invalid", None
    else:
        email, hashed = body.email.casefold(), hasher.hash(body.password)
    try:
        with transaction(True) as db:
            u = User(**fields, email=email, password_hash=hashed)
            db.add(u)
            db.flush()
            db.add_all([Cart(user_id=u.id), Conversation(user_id=u.id)])
            return issue(u.id)
    except IntegrityError:
        raise Problem("duplicate", "This email is already registered.", 409)


def login(body):
    with transaction() as db:
        u = db.scalar(select(User).where(User.email == body.email.casefold()))
    try:
        require(
            u and u.password_hash and hasher.verify(u.password_hash, body.password),
            "unauthorized",
            "Invalid email or password.",
            401,
        )
    except VerificationError:
        raise Problem("unauthorized", "Invalid email or password.", 401)
    return issue(u.id)
