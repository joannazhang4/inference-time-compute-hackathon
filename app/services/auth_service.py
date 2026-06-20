"""
AWS Cognito user registration and authentication.

Cognito stores non-medical user attributes (email, name, DOB, role, etc.).
Medical PDFs are stored in PostgreSQL with column-level encryption via
app.services.encryption_service.
"""

import os
import hmac
import hashlib
import base64

import boto3
from botocore.exceptions import ClientError

_POOL_ID    = os.getenv("COGNITO_USER_POOL_ID", "")
_CLIENT_ID  = os.getenv("COGNITO_CLIENT_ID", "")
_CLIENT_SEC = os.getenv("COGNITO_CLIENT_SECRET", "")  # optional — only if app client has a secret
_REGION     = os.getenv("AWS_REGION", "us-east-1")


def _client():
    return boto3.client("cognito-idp", region_name=_REGION)


def _secret_hash(username: str) -> str | None:
    """Compute SECRET_HASH when the Cognito app client has a client secret."""
    if not _CLIENT_SEC:
        return None
    msg = (username + _CLIENT_ID).encode()
    sig = hmac.new(_CLIENT_SEC.encode(), msg, hashlib.sha256).digest()
    return base64.b64encode(sig).decode()


def register_patient(
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    dob: str,       # "MM/DD/YYYY" or ISO
    gender: str,
) -> str:
    """
    Create a patient account in Cognito.
    Returns the Cognito sub (user UUID) on success.
    Raises ValueError with a user-friendly message on failure.
    """
    attrs = [
        {"Name": "email",        "Value": email},
        {"Name": "given_name",   "Value": first_name},
        {"Name": "family_name",  "Value": last_name},
        {"Name": "birthdate",    "Value": _normalise_dob(dob)},
        {"Name": "gender",       "Value": gender},
        {"Name": "custom:role",  "Value": "patient"},
    ]
    kwargs = dict(
        ClientId=_CLIENT_ID,
        Username=email,
        Password=password,
        UserAttributes=attrs,
    )
    sh = _secret_hash(email)
    if sh:
        kwargs["SecretHash"] = sh

    try:
        resp = _client().sign_up(**kwargs)
        return resp["UserSub"]
    except ClientError as e:
        raise ValueError(_cognito_message(e)) from e


def register_coordinator(
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    company: str,
    job_position: str,
) -> str:
    """
    Create a coordinator account in Cognito.
    Returns the Cognito sub on success.
    """
    attrs = [
        {"Name": "email",                   "Value": email},
        {"Name": "given_name",              "Value": first_name},
        {"Name": "family_name",             "Value": last_name},
        {"Name": "custom:role",             "Value": "coordinator"},
        {"Name": "custom:company",          "Value": company},
        {"Name": "custom:job_position",     "Value": job_position},
    ]
    kwargs = dict(
        ClientId=_CLIENT_ID,
        Username=email,
        Password=password,
        UserAttributes=attrs,
    )
    sh = _secret_hash(email)
    if sh:
        kwargs["SecretHash"] = sh

    try:
        resp = _client().sign_up(**kwargs)
        return resp["UserSub"]
    except ClientError as e:
        raise ValueError(_cognito_message(e)) from e


def authenticate(email: str, password: str) -> dict:
    """
    Returns {'AccessToken': ..., 'IdToken': ..., 'RefreshToken': ...} on success.
    Raises ValueError on failure.
    """
    kwargs = dict(
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": email, "PASSWORD": password},
        ClientId=_CLIENT_ID,
    )
    sh = _secret_hash(email)
    if sh:
        kwargs["AuthParameters"]["SECRET_HASH"] = sh

    try:
        resp = _client().initiate_auth(**kwargs)
        return resp["AuthenticationResult"]
    except ClientError as e:
        raise ValueError(_cognito_message(e)) from e


def get_user_attributes(access_token: str) -> dict:
    """
    Return user attributes from Cognito for a given access token.
    Returns a dict like {sub, email, given_name, family_name, custom:role, ...}
    """
    try:
        resp = _client().get_user(AccessToken=access_token)
        attrs = {a["Name"]: a["Value"] for a in resp["UserAttributes"]}
        attrs["username"] = resp["Username"]
        return attrs
    except ClientError as e:
        raise ValueError(_cognito_message(e)) from e


# ── helpers ──────────────────────────────────────────────────────────────────

def _normalise_dob(dob: str) -> str:
    """Convert MM/DD/YYYY → YYYY-MM-DD (Cognito birthdate format)."""
    dob = dob.strip()
    if "/" in dob:
        parts = dob.split("/")
        if len(parts) == 3:
            mm, dd, yyyy = parts
            return f"{yyyy.strip()}-{mm.strip().zfill(2)}-{dd.strip().zfill(2)}"
    return dob  # assume already ISO


def _cognito_message(e: ClientError) -> str:
    code = e.response["Error"]["Code"]
    msg  = e.response["Error"].get("Message", str(e))
    friendly = {
        "UsernameExistsException":    "An account with this email already exists.",
        "InvalidPasswordException":   "Password must be at least 8 characters with uppercase, number, and symbol.",
        "InvalidParameterException":  "Invalid registration data — please check your entries.",
        "NotAuthorizedException":     "Incorrect email or password.",
        "UserNotFoundException":      "No account found with that email.",
    }
    return friendly.get(code, msg)
