
import hashlib
import hmac
import secrets
import os
import time
import json
import base64


SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "CHANGE_THIS_DEVELOPMENT_SECRET_BEFORE_DEPLOYMENT"
)

TOKEN_TTL_SECONDS = 60 * 60 * 12

PROPOSAL_REVIEW_TTL_SECONDS = 60 * 30


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200_000
    ).hex()

    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, salt, expected = stored.split("$", 2)

        if algorithm != "pbkdf2_sha256":
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200_000
        ).hex()

        return hmac.compare_digest(actual, expected)

    except Exception:
        return False


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _sign_payload(payload: dict) -> str:
    header = _b64(
        json.dumps(
            {"alg": "HS256", "typ": "JWT"}
        ).encode()
    )

    body = _b64(
        json.dumps(payload).encode()
    )

    signing = f"{header}.{body}"

    signature = _b64(
        hmac.new(
            SECRET_KEY.encode(),
            signing.encode(),
            hashlib.sha256
        ).digest()
    )

    return f"{signing}.{signature}"


def _verify_signed_token(token: str):
    try:
        header, body, signature = token.split(".")

        signing = f"{header}.{body}"

        expected = _b64(
            hmac.new(
                SECRET_KEY.encode(),
                signing.encode(),
                hashlib.sha256
            ).digest()
        )

        if not hmac.compare_digest(signature, expected):
            return None

        payload = json.loads(
            base64.urlsafe_b64decode(
                body + "=" * (-len(body) % 4)
            )
        )

        if payload.get("exp", 0) < time.time():
            return None

        return payload

    except Exception:
        return None


# Existing login JWT functions

def create_token(user_id: int, role: str) -> str:
    return _sign_payload({
        "sub": str(user_id),
        "role": role,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    })


def decode_token(token: str):
    data = _verify_signed_token(token)

    if not data:
        return None

    if "sub" not in data or "role" not in data:
        return None

    return data


# New proposal review token functions


def create_proposal_review_token(
    user_id: int,
    project_id: int,
    proposal: str
) -> str:

    proposal_hash = hashlib.sha256(
        proposal.encode("utf-8")
    ).hexdigest()

    payload = {
        "type": "proposal_review",
        "user_id": user_id,
        "project_id": project_id,
        "proposal_hash": proposal_hash,
        "nonce": secrets.token_urlsafe(16),
        "exp": int(time.time()) + PROPOSAL_REVIEW_TTL_SECONDS,
    }

    return _sign_payload(payload)

def verify_proposal_review_token(
    token: str,
    user_id: int,
    project_id: int,
    proposal: str
) -> bool:

    payload = _verify_signed_token(token)

    if not payload:
        return False

    submitted_hash = hashlib.sha256(
        proposal.encode("utf-8")
    ).hexdigest()

    return (
        payload.get("type") == "proposal_review"
        and payload.get("user_id") == user_id
        and payload.get("project_id") == project_id
        and hmac.compare_digest(
            payload.get("proposal_hash", ""),
            submitted_hash
        )
    )
