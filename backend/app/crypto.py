import os
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from .config import SECRET_KEY, DATA_DIR

_fernet = None


def _get_fernet():
    global _fernet
    if _fernet is not None:
        return _fernet
    if SECRET_KEY:
        raw = SECRET_KEY.encode()
    else:
        # Dev fallback: /data/.secret_key faylinda saxlanilan acar
        path = os.path.join(DATA_DIR, ".secret_key")
        if os.path.exists(path):
            with open(path, "rb") as f:
                raw = f.read()
        else:
            raw = Fernet.generate_key()
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(path, "wb") as f:
                f.write(raw)
    key = base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
    _fernet = Fernet(key)
    return _fernet


def encrypt(value: str) -> str:
    if not value:
        return ""
    return _get_fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    if not value:
        return ""
    try:
        return _get_fernet().decrypt(value.encode()).decode()
    except (InvalidToken, ValueError):
        # Acar deyishib / deyer poskendir - deshifre etmek mumkun deyil.
        # Deyer hech vaxt loglanmir.
        import logging

        logging.getLogger("tsu").error(
            "Secret deshifre edilmedi: SECRET_KEY deyishib veya shifreli deyer xarabdadir. "
            "Secretleri yeniden yazin (Ayarlar sehifesi)."
        )
        return ""
