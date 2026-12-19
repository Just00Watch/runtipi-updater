import re
import time
import logging
import collections

_log = logging.getLogger("tsu")
_ring = collections.deque(maxlen=1000)
_lock_lock = __import__("threading").Lock()
_counter = 0

# Loglanmashi qadagan tokenler (sanitize ucun)
_secrets = set()
_URL_AUTH_RE = re.compile(r"(https?://)([^:/\s]+):([^@\s]+)@")


def add_secret(value: str):
    if value and len(value) > 3:
        _secrets.add(value)


def sanitize(msg: str) -> str:
    s = str(msg)
    for sec in _secrets:
        s = s.replace(sec, "***")
    # URL ichindeki basic auth: https://user:token@... -> https://user:***@
    s = _URL_AUTH_RE.sub(r"\1\2:***@", s)
    return s


class RingHandler(logging.Handler):
    def emit(self, record):
        global _counter
        with _lock_lock:
            _counter += 1
            _ring.append(
                {
                    "i": _counter,
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(record.created)),
                    "level": record.levelname,
                    "msg": sanitize(record.getMessage()),
                }
            )


def setup():
    if _log.handlers:
        return
    from .config import LOG_PATH

    _log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    rh = RingHandler()
    rh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    try:
        fh = logging.FileHandler(LOG_PATH)
        fh.setFormatter(fmt)
        _log.addHandler(fh)
    except OSError:
        pass
    _log.addHandler(rh)
    _log.addHandler(sh)


def info(msg):
    _log.info(sanitize(msg))


def warning(msg):
    _log.warning(sanitize(msg))


def error(msg):
    _log.error(sanitize(msg))


def exception(msg):
    _log.exception(sanitize(msg))


def recent(since: int = 0):
    with _lock_lock:
        return [e for e in _ring if e["i"] > since]
