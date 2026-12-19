import asyncio
import json
import threading
import difflib

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from . import (
    auth, db, logger, updater, scheduler, git_ops, editors,
    versioning, registry, notifications,
)

router = APIRouter(prefix="/api")


# ---------- Modeller ----------


class LoginIn(BaseModel):
    password: str


class SettingsIn(BaseModel):
    repo_url: str | None = None
    branch: str | None = None
    git_author_name: str | None = None
    git_author_email: str | None = None
    github_token: str | None = None
    docker_hub_username: str | None = None
    docker_hub_token: str | None = None
    check_schedule_cron: str | None = None
    check_interval_hours: int | None = None
    mode: str | None = None
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    notifications_enabled: bool | None = None


class AppSettingsIn(BaseModel):
    tracked: bool | None = None
    pinned_version: str | None = None
    mode: str | None = None
    update_all_services: bool | None = None
    ignored_services: list[str] | None = None


class UpdateIn(BaseModel):
    version: str | None = None


# ---------- Auth ----------


@router.get("/health")
def health():
    return {"ok": True}


@router.post("/login")
def login(body: LoginIn, response: Response):
    return auth.login(body.password, response)


@router.post("/logout")
def logout(response: Response):
    return auth.logout(response)


@router.get("/me")
def me(request: Request):
    return {
        "authenticated": auth.is_authed(request),
        "default_password": auth.is_default_password(),
    }


# ---------- Settings ----------


@router.get("/settings", dependencies=[Depends(auth.require_auth)])
def get_settings_route():
    return db.masked_settings()


@router.put("/settings", dependencies=[Depends(auth.require_auth)])
def put_settings(body: SettingsIn):
    from .crypto import encrypt
    from .db import save_settings, SECRET_FIELDS

    cur = db.get_settings()
    update = {}
    for k, v in body.model_dump(exclude_none=True).items():
        if k in SECRET_FIELDS:
            # maskelenmis deyer geri gonderilibse toxunmuruq
            if v and set(v) <= {"*"}:
                continue
            if v == "":
                update[k] = ""  # temizle
            elif v != cur.get(k):
                update[k] = v
                logger.add_secret(v)
            else:
                update[k] = v
        else:
            update[k] = v
    if "mode" in update and update["mode"] not in ("auto", "approval"):
        raise HTTPException(400, "Rejim 'auto' ve ya 'approval' olmalidir")
    if "check_schedule_cron" in update and update["check_schedule_cron"]:
        try:
            from apscheduler.triggers.cron import CronTrigger
            CronTrigger.from_crontab(update["check_schedule_cron"])
        except ValueError:
            raise HTTPException(400, "Cron ifadesi yanlishdir")
    save_settings(update)
    scheduler.configure()
    return {"ok": True}


@router.post("/test-telegram", dependencies=[Depends(auth.require_auth)])
def test_telegram():
    s = db.get_settings()
    if not s.get("telegram_bot_token") or not s.get("telegram_chat_id"):
        raise HTTPException(400, "Telegram token / chat id yazilmayib")
    ok = notifications.send("Tipi Store Updater: test bildirishi")
    if not ok:
        raise HTTPException(502, "Telegram bildirishi gonderilmedi")
    return {"ok": True}


@router.post("/test-repo", dependencies=[Depends(auth.require_auth)])
def test_repo():
    # 1) Oxuma icazesi: klon/pull
    try:
        repo = git_ops.ensure_repo()
        commit = repo.head.commit.hexsha[:8]
    except Exception as e:
        raise HTTPException(502, str(e))
    # 2) Push icazesi: git push --dry-run (hech bir shey gondermir)
    try:
        git_ops.verify_push_access(repo)
    except Exception as e:
        raise HTTPException(
            502,
            "Repo oxunur, amma push icazesi yoxdur. Tokenin Contents: Read and write "
            "icazesine malik oldugunu yoxlayin.",
        )
    return {"ok": True, "commit": commit, "push": True}


# ---------- Status ----------


@router.get("/status", dependencies=[Depends(auth.require_auth)])
def status():
    rows = db.q("SELECT status, COUNT(*) c FROM apps GROUP BY status")
    counts = {r["status"]: r["c"] for r in rows}
    total = sum(counts.values())
    return {
        "total_apps": total,
        "up_to_date": counts.get("ok", 0),
        "updates_available": counts.get("update_available", 0),
        "errors": counts.get("error", 0),
        "not_trackable": counts.get("not_trackable", 0),
        "last_check": db.get_setting("last_check"),
        "next_check": scheduler.next_run(),
        "checking": updater.is_running(),
        "mode": db.get_settings().get("mode"),
    }


@router.post("/check", dependencies=[Depends(auth.require_auth)])
def check_now(dry_run: bool = False):
    if updater.is_running():
        raise HTTPException(409, "Yoxlama onsuz de ishleyir")
    threading.Thread(
        target=updater.run_check, kwargs={"dry_run": dry_run, "trigger": "manual"},
        daemon=True,
    ).start()
    return {"ok": True, "started": True, "dry_run": dry_run}


# ---------- Apps ----------


def _app_or_404(name):
    row = db.get_app(name)
    if not row:
        raise HTTPException(404, f"'{name}' appi tapilmadi")
    return row


@router.get("/apps", dependencies=[Depends(auth.require_auth)])
def list_apps(search: str = "", status: str = "all"):
    apps = db.list_apps()
    out = []
    for a in apps:
        if search and search.lower() not in a["name"].lower():
            continue
        if status != "all" and a["status"] != status:
            continue
        a = dict(a)
        try:
            a["services"] = json.loads(a.get("services") or "{}")
        except json.JSONDecodeError:
            a["services"] = {}
        try:
            a["ignored_services"] = json.loads(a.get("ignored_services") or "[]")
        except json.JSONDecodeError:
            a["ignored_services"] = []
        out.append(a)
    return out


@router.get("/apps/{name}", dependencies=[Depends(auth.require_auth)])
def app_detail(name: str):
    a = _app_or_404(name)
    try:
        a["services"] = json.loads(a.get("services") or "{}")
    except json.JSONDecodeError:
        a["services"] = {}
    return a


@router.put("/apps/{name}", dependencies=[Depends(auth.require_auth)])
def app_update_settings(name: str, body: AppSettingsIn):
    _app_or_404(name)
    update = {}
    if body.tracked is not None:
        update["tracked"] = 1 if body.tracked else 0
    if body.pinned_version is not None:
        update["pinned_version"] = body.pinned_version or None
    if body.mode is not None:
        if body.mode not in ("auto", "manual"):
            raise HTTPException(400, "App rejimi 'auto' ve ya 'manual' olmalidir")
        update["mode"] = body.mode
    if body.update_all_services is not None:
        update["update_all_services"] = 1 if body.update_all_services else 0
    if body.ignored_services is not None:
        update["ignored_services"] = json.dumps(body.ignored_services)
    if update:
        db.upsert_app(name, **update)
    return {"ok": True}


@router.post("/apps/{name}/update", dependencies=[Depends(auth.require_auth)])
def app_update_now(name: str, body: UpdateIn | None = None):
    row = _app_or_404(name)
    target = (body.version if body else None) or row["latest_version"]
    if not target:
        raise HTTPException(400, "Hedef versiya yoxdur - evvelce yoxlama ishletin")
    try:
        result = updater.apply_update(name, target)
        return result
    except Exception as e:
        raise HTTPException(502, str(e))


@router.get("/apps/{name}/diff", dependencies=[Depends(auth.require_auth)])
def app_diff(name: str, target: str | None = None):
    """Compose + config deyishikliklerinin ferqlerini (dry-run) qaytarir."""
    from .config import REPO_DIR
    import os

    row = _app_or_404(name)
    app_dir = os.path.join(REPO_DIR, "apps", name)
    compose_path = editors.find_compose_path(app_dir)
    cfg_path = os.path.join(app_dir, "config.json")
    if not compose_path or not os.path.isfile(cfg_path):
        raise HTTPException(404, "compose/config fayli tapilmadi")

    target = target or row.get("latest_version")
    if not target:
        raise HTTPException(400, "Hedef versiya yoxdur")

    snap = {}
    try:
        snap = json.loads(row.get("services") or "{}")
    except json.JSONDecodeError:
        pass
    main = editors.main_service(snap.keys(), name)
    new_tags = {main: target}
    if row.get("update_all_services"):
        for svc, e in snap.items():
            if svc == main:
                continue
            if e.get("latest_tag") and e.get("update_type"):
                new_tags[svc] = e["latest_tag"]

    with open(compose_path, encoding="utf-8") as f:
        old_text = f.read()
    new_text, _ = editors.update_compose_text(compose_path, old_text, new_tags)

    with open(cfg_path, encoding="utf-8") as f:
        old_cfg = json.load(f)
    new_cfg = editors.update_config(json.loads(json.dumps(old_cfg)), target)
    cfg_changes = [
        {"field": "version", "old": old_cfg.get("version"), "new": target},
        {"field": "tipi_version", "old": old_cfg.get("tipi_version", 0),
         "new": new_cfg.get("tipi_version", 1)},
    ]

    unified = "\n".join(difflib.unified_diff(
        old_text.splitlines(), new_text.splitlines(),
        fromfile=f"apps/{name}/compose (movcud)",
        tofile=f"apps/{name}/compose (yeni)", lineterm="",
    ))
    return {
        "app": name,
        "target": target,
        "compose_unified": unified,
        "compose_old": old_text,
        "compose_new": new_text,
        "config_changes": cfg_changes,
    }


# ---------- History ----------


@router.get("/history", dependencies=[Depends(auth.require_auth)])
def history(limit: int = Query(200, le=1000)):
    return db.list_history(limit)


@router.post("/history/{hid}/revert", dependencies=[Depends(auth.require_auth)])
def history_revert(hid: int):
    try:
        return updater.revert(hid)
    except Exception as e:
        raise HTTPException(502, str(e))


# ---------- Logs ----------


@router.get("/logs", dependencies=[Depends(auth.require_auth)])
def logs(since: int = 0):
    return logger.recent(since)


@router.get("/logs/stream", dependencies=[Depends(auth.require_auth)])
async def logs_stream(request: Request):
    async def gen():
        idx = 0
        while True:
            if await request.is_disconnected():
                break
            entries = logger.recent(idx)
            for e in entries:
                idx = e["i"]
                yield f"data: {json.dumps(e, ensure_ascii=False)}\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(gen(), media_type="text/event-stream")
