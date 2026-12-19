import os
import time

from .config import LOCK_PATH, STALE_LOCK_SECONDS

_fh = None


def acquire_lock():
    """Lock fayli yaradir; movcuddursa kohne olub-olmadigini yoxlayir."""
    global _fh
    try:
        _fh = open(LOCK_PATH, "x")
        _fh.write(str(os.getpid()))
        _fh.flush()
        return True
    except FileExistsError:
        try:
            age = time.time() - os.path.getmtime(LOCK_PATH)
        except OSError:
            age = 0
        if age > STALE_LOCK_SECONDS:
            try:
                os.remove(LOCK_PATH)
            except OSError:
                return False
            return acquire_lock()
        return False


def release_lock():
    global _fh
    if _fh:
        try:
            _fh.close()
        except OSError:
            pass
        _fh = None
    try:
        os.remove(LOCK_PATH)
    except FileNotFoundError:
        pass
