import os
import time
import threading

from .config import DB_PATH

_local = threading.local()


def get_conn():
    conn = getattr(_local, "conn", None)
    if conn is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = __import__("sqlite3").connect(DB_PATH, check_same_thread=False, timeout=30)
        conn.row_factory = __import__("sqlite3").Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        _local.conn = conn
    return conn


def init_db():
    c = get_conn()
    c.executescript(
        """
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, value TEXT
    );
    CREATE TABLE IF NOT EXISTS apps (
        name TEXT PRIMARY KEY,
        version TEXT,
        tipi_version INTEGER DEFAULT 0,
        latest_version TEXT,
        update_type TEXT,
        status TEXT DEFAULT 'ok',
        not_trackable INTEGER DEFAULT 0,
        tracked INTEGER DEFAULT 1,
        pinned_version TEXT,
        mode TEXT DEFAULT 'auto',
        update_all_services INTEGER DEFAULT 0,
        ignored_services TEXT DEFAULT '[]',
        services TEXT DEFAULT '{}',
        changelog_url TEXT,
        last_check TEXT,
        error TEXT
    );
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT, app TEXT, action TEXT,
        old TEXT, new TEXT, result TEXT, details TEXT, commit_sha TEXT
    );
    """
    )
    c.commit()


def q(sql, params=()):
    return get_conn().execute(sql, params).fetchall()


def x(sql, params=()):
    c = get_conn()
    c.execute(sql, params)
    c.commit()


# ---------------- Settings ----------------

DEFAULTS = {
    "repo_url": "",
    "branch": "main",
    "git_author_name": "Tipi Store Updater",
    "git_author_email": "updater@tipi.local",
    "github_token": "",
    "docker_hub_username": "",
    "docker_hub_token": "",
    "check_schedule_cron": "",
    "check_interval_hours": 12,
    "mode": "approval",  # approval | auto
    "telegram_bot_token": "",
    "telegram_chat_id": "",
    "notifications_enabled": False,
}

SECRET_FIELDS = ("github_token", "docker_hub_token", "telegram_bot_token")


def get_settings():
    from .crypto import decrypt

    rows = q("SELECT key, value FROM settings")
    stored = {r["key"]: r["value"] for r in rows}
    out = dict(DEFAULTS)
    for k, v in stored.items():
        if k in SECRET_FIELDS:
            out[k] = decrypt(v)
            continue
        cur = out.get(k)
        if isinstance(cur, bool):
            out[k] = str(v).lower() in ("1", "true", "yes")
        elif isinstance(cur, int) and not isinstance(cur, bool):
            try:
                out[k] = int(v)
            except (TypeError, ValueError):
                pass
        else:
            out[k] = v
    return out


def save_settings(update: dict):
    from .crypto import encrypt

    for k, v in update.items():
        if k in SECRET_FIELDS:
            v = encrypt(v) if v else ""
        elif isinstance(v, bool):
            v = "1" if v else "0"
        x(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (k, str(v)),
        )


def get_setting(key, default=None):
    row = q("SELECT value FROM settings WHERE key=?", (key,))
    return row[0]["value"] if row else default


def set_setting(key, value):
    x(
        "INSERT INTO settings(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )


def masked_settings():
    """UI ucun: secret saeleri maskelenmis settings."""
    s = get_settings()
    out = {k: v for k, v in s.items() if k not in SECRET_FIELDS}
    for k in SECRET_FIELDS:
        out[k] = "*" * 8 if s.get(k) else ""
    return out


# ---------------- Apps ----------------


def get_app(name):
    rows = q("SELECT * FROM apps WHERE name=?", (name,))
    return dict(rows[0]) if rows else None


def upsert_app(name, **fields):
    cols = ["version", "tipi_version", "latest_version", "update_type", "status",
            "not_trackable", "tracked", "pinned_version", "mode",
            "update_all_services", "ignored_services", "services",
            "changelog_url", "last_check", "error"]
    sets = ", ".join(f"{c}=?" for c in fields)
    cols_sql = ", ".join(cols)
    placeholders = ", ".join(["?"] * len(cols))
    values = [fields.get(c) for c in cols]
    x(
        f"INSERT INTO apps(name, {cols_sql}) VALUES(?, {placeholders}) "
        f"ON CONFLICT(name) DO UPDATE SET {sets}",
        [name] + values + [fields.get(c) for c in cols],
    )


def list_apps():
    return [dict(r) for r in q("SELECT * FROM apps ORDER BY name")]


# ---------------- History ----------------


def add_history(app, action, old="", new="", result="", details="", commit_sha=""):
    x(
        "INSERT INTO history(ts, app, action, old, new, result, details, commit_sha) "
        "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
        (
            time.strftime("%Y-%m-%d %H:%M:%S"),
            app,
            action,
            old,
            new,
            result,
            details,
            commit_sha,
        ),
    )


def list_history(limit=200):
    return [dict(r) for r in q(
        "SELECT * FROM history ORDER BY id DESC LIMIT ?", (int(limit),)
    )]


def get_history(hid):
    rows = q("SELECT * FROM history WHERE id=?", (hid,))
    return dict(rows[0]) if rows else None
