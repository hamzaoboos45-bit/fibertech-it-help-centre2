"""Small signed bearer-token helper. Configure AUTH_SECRET before deployment."""
import base64, hashlib, hmac, json, os, time

def _b64(data): return base64.urlsafe_b64encode(data).decode().rstrip("=")
def _unb64(value): return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
def issue_token(email, role, ttl_seconds=3600):
    payload = {"email": email.lower(), "role": role, "exp": int(time.time()) + ttl_seconds}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    secret = os.environ.get("AUTH_SECRET", "").encode()
    if len(secret) < 32: raise RuntimeError("AUTH_SECRET must be set to a random secret of at least 32 characters")
    signature = _b64(hmac.new(secret, body.encode(), hashlib.sha256).digest())
    return body + "." + signature
def verify_token(token):
    try:
        body, signature = token.split(".")
        secret = os.environ.get("AUTH_SECRET", "").encode()
        if len(secret) < 32: return None
        expected = _b64(hmac.new(secret, body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected): return None
        payload = json.loads(_unb64(body))
        if int(payload.get("exp", 0)) <= int(time.time()): return None
        if payload.get("role") not in ("customer", "admin", "analyst", "support"): return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError, KeyError): return None
def get_claims():
    from flask import request
    auth = request.headers.get("Authorization", "")
    return verify_token(auth[7:].strip()) if auth.startswith("Bearer ") else None
def require_role(role):
    from functools import wraps
    from flask import jsonify
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            claims = get_claims()
            if not claims or claims.get("role") != role:
                return jsonify({"error": "Unauthorized"}), 401

            # Re-check database-backed staff accounts on every request so role
            # changes and deactivation take effect immediately.
            if claims.get("role") in ("admin", "analyst", "support"):
                bootstrap_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
                if claims.get("email", "").lower() != bootstrap_email:
                    try:
                        from ..models import User
                        user = User.query.filter_by(email=claims.get("email", "").lower()).first()
                    except Exception:
                        user = None
                    if user is None or user.status != "active" or user.role != claims.get("role"):
                        return jsonify({"error": "Unauthorized"}), 401
            return fn(*args, **kwargs)
        return wrapper
    return decorator
