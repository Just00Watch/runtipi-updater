import hmac
import hashlib

from fastapi import HTTPException, Request, Response

from .config import ADMIN_PASSWORD, SECRET_KEY

COOKIE_NAME = "tsu_session"


def _expected_token():
    key = (SECRET_KEY or "tsu-dev-key").encode()
    return hmac.new(key, b"tsu-admin-session", hashlib.sha256).hexdigest()


def is_default_password():
    return ADMIN_PASSWORD == "admin"


def login(password: str, response: Response):
    if not password or not hmac.compare_digest(password, ADMIN_PASSWORD):
        raise HTTPException(status_code=401, detail="Sifre yanlishdir")
    response.set_cookie(
        COOKIE_NAME, _expected_token(),
        httponly=True, samesite="lax", max_age=7 * 24 * 3600,
    )
    return {"ok": True}


def logout(response: Response):
    response.delete_cookie(COOKIE_NAME)
    return {"ok": True}


def is_authed(request: Request) -> bool:
    return request.cookies.get(COOKIE_NAME) == _expected_token()


def require_auth(request: Request):
    if not is_authed(request):
        raise HTTPException(status_code=401, detail="Giris icaze verilmeyib")
    return True
