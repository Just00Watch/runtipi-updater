import requests

from . import db, logger


def send(text):
    """Telegram bildirishi gonderir (konfiqurasiya edilmemishse susur)."""
    s = db.get_settings()
    if not s.get("notifications_enabled"):
        return False
    token, chat_id = s.get("telegram_bot_token"), s.get("telegram_chat_id")
    if not token or not chat_id:
        return False
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text[:4000]},
            timeout=10,
        )
        r.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Telegram bildirishi gonderilmedi: {e}")
        return False


def updates_found(updates):
    if not updates:
        return
    lines = ["Yeni versiyalar tapildi:"]
    for u in updates:
        lines.append(f"- {u['name']}: {u['old']} -> {u['new']} ({u['type']})")
    send("\n".join(lines))


def push_done(app, old, new):
    send(f"Push tamamlandi: {app} {old} -> {new}")


def push_error(app, error):
    send(f"Push xetasi ({app}): {error}")


def error(msg):
    send(f"Xeta: {msg}")
