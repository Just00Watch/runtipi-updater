import os
import json
import threading

from . import db, registry, versioning, editors, git_ops, notifications, logger
from .config import REPO_DIR
from .lock import acquire_lock, release_lock

_running = threading.Event()


def is_running():
    return _running.is_set()


# ------------------------------------------------------------------
# Yoxlama (check)
# ------------------------------------------------------------------


def run_check(dry_run=False, trigger="manual"):
    """Butun apps/* uchun registry yoxlamasi + (rejimden asili) avtomatik yenilEmE."""
    if _running.is_set() or not acquire_lock():
        logger.warning("Basqa bir yoxlama hal-hazirda ishleyir; bu cagirish atildi")
        return {"ok": False, "error": "Basqa bir yoxlama ishleyir, gozleyin"}
    _running.set()
    updates = []
    errors = 0
    try:
        settings = db.get_settings()
        repo = git_ops.ensure_repo()
        apps_root = os.path.join(REPO_DIR, "apps")
        if not os.path.isdir(apps_root):
            raise RuntimeError("Repoda 'apps' qovlugu tapilmadi")
        for name in sorted(os.listdir(apps_root)):
            app_dir = os.path.join(apps_root, name)
            if not os.path.isdir(app_dir):
                continue
            try:
                res = _check_app(repo, name, app_dir, settings, dry_run, updates)
                if res == "error":
                    errors += 1
            except Exception as e:
                errors += 1
                logger.exception(f"App yoxlanarken xeta ({name}): {e}")
                db.upsert_app(name, status="error", error=str(e), last_check=_now())
                db.add_history(name, "check", result="error", details=str(e))
        db.set_setting("last_check", _now())
        db.add_history("", "check", result="success",
                       details=f"Yoxlama bitdi: {len(updates)} yenilEmE, {errors} xeta")
        logger.info(f"Yoxlama bitdi: {len(updates)} yeni versiya, {errors} xeta")
        if not dry_run:
            notifications.updates_found(updates)
        return {"ok": True, "updates": updates, "errors": errors, "dry_run": dry_run}
    except Exception as e:
        logger.error(f"Yoxlama xetasi: {e}")
        db.add_history("", "check", result="error", details=str(e))
        notifications.error(f"Yoxlama alinmadi: {e}")
        return {"ok": False, "error": str(e)}
    finally:
        release_lock()
        _running.clear()


def _check_app(repo, name, app_dir, settings, dry_run, updates):
    cfg_path = os.path.join(app_dir, "config.json")
    compose_path = editors.find_compose_path(app_dir)
    if not os.path.isfile(cfg_path) or not compose_path:
        db.upsert_app(name, status="error",
                      error="config.json ve ya docker-compose fayli tapilmadi",
                      last_check=_now())
        logger.warning(f"{name}: config.json / compose fayli tapilmadi")
        return "error"

    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    with open(compose_path, encoding="utf-8") as f:
        compose_text = f.read()
    data = editors.parse_compose_text(compose_text)
    imgs = editors.service_images(data)
    main = editors.main_service(imgs.keys(), name)

    services_info, latest_main, type_main = {}, None, None
    not_trackable, error_msg = False, None
    for svc, img in imgs.items():
        info = registry.parse_image(img)
        entry = {"service": svc, "image": img, "current_tag": info["tag"] if info else None}
        if not info or not info["tag"] or versioning.tag_flavor(info["tag"]) is None:
            entry.update(not_trackable=True,
                         reason=f"'{info['tag'] if info else img}' versiya tagi deyil")
            if svc == main:
                not_trackable = True
            services_info[svc] = entry
            continue
        try:
            tags = registry.list_tags(info, settings)
            best = versioning.pick_new_tag(info["tag"], tags)
            if best:
                entry.update(latest_tag=best,
                             update_type=versioning.classify_update(info["tag"], best))
                if svc == main:
                    latest_main, type_main = best, entry["update_type"]
        except Exception as e:
            entry["error"] = str(e)
            if svc == main:
                error_msg = str(e)
        services_info[svc] = entry

    main_info = registry.parse_image(imgs.get(main, ""))
    changelog = registry.changelog_url(main_info)

    row = db.get_app(name) or {}
    ignored = _ignored_list(row)
    if main in ignored:
        not_trackable = True
        error_msg = "Esas servis ignore edilib"

    if error_msg:
        status, val = "error", 0
    elif not_trackable:
        status, val = "not_trackable", 1
    elif latest_main:
        status, val = "update_available", 0
    else:
        status, val = "ok", 0

    db.upsert_app(
        name,
        version=cfg.get("version"),
        tipi_version=cfg.get("tipi_version", 0),
        latest_version=latest_main,
        update_type=type_main,
        status=status,
        not_trackable=val,
        services=json.dumps(services_info, ensure_ascii=False),
        changelog_url=changelog,
        last_check=_now(),
        error=error_msg,
    )

    if latest_main and type_main:
        logger.info(f"{name}: yeni versiya {cfg.get('version')} -> {latest_main} ({type_main})")
        updates.append({"name": name, "old": cfg.get("version"),
                        "new": latest_main, "type": type_main})

    # Avtomatik push: yalniz auto rejim + auto app + major deyil + pin yoxdur
    if (not dry_run and latest_main and type_main and row.get("tracked", 1)
            and not row.get("pinned_version")
            and settings.get("mode") == "auto"
            and (row.get("mode") or "auto") == "auto"
            and type_main != "major"):
        try:
            apply_update(name, latest_main)
        except Exception as e:
            logger.error(f"{name}: avtomatik yenilEmE alinmadi: {e}")
    return "error" if error_msg else "ok"


# ------------------------------------------------------------------
# YenilEmE tetbiqi
# ------------------------------------------------------------------


def apply_update(app_name, new_version):
    """Bir appi yenile compose + config.json editlerek, commit + push."""
    settings = db.get_settings()
    repo = git_ops.ensure_repo()
    app_dir = os.path.join(REPO_DIR, "apps", app_name)
    compose_path = editors.find_compose_path(app_dir)
    cfg_path = os.path.join(app_dir, "config.json")
    if not compose_path or not os.path.isfile(cfg_path):
        raise RuntimeError("compose/config.json fayli tapilmadi")

    row = db.get_app(app_name) or {}
    ignored = _ignored_list(row)
    snap = {}
    try:
        snap = json.loads(row.get("services") or "{}")
    except json.JSONDecodeError:
        pass
    main = editors.main_service(snap.keys(), app_name)

    # Yeni tagler: esas servis her zaman, diger serviser yalniz icaze verilibse
    new_tags = {}
    if main and main not in ignored and new_version:
        new_tags[main] = new_version
    if row.get("update_all_services"):
        for svc, entry in snap.items():
            if svc == main or svc in ignored:
                continue
            lt = entry.get("latest_tag")
            if lt and versioning.tag_flavor(lt) is not None and entry.get("update_type"):
                new_tags[svc] = lt

    with open(cfg_path, encoding="utf-8") as f:
        old_cfg_text = f.read()
    old_cfg = json.loads(old_cfg_text)
    old_version = old_cfg.get("version") or "?"

    with open(compose_path, encoding="utf-8") as f:
        old_text = f.read()
    new_text, changed = editors.update_compose_text(compose_path, old_text, new_tags)
    ok, err = editors.validate_compose_text(
        new_text, is_json=compose_path.endswith(".json"))
    if not ok:
        raise RuntimeError(f"YAML validasiyasi alinmadi: {err}")

    new_cfg = editors.update_config(json.loads(old_cfg_text), new_version)
    new_cfg_text = json.dumps(new_cfg, indent=2, ensure_ascii=False) + "\n"
    ok, err = editors.validate_config_text(new_cfg_text)
    if not ok:
        raise RuntimeError(f"config.json validasiyasi alinmadi: {err}")

    if not changed and new_cfg_text == old_cfg_text:
        logger.info(f"{app_name}: deyishiklik yoxdur, kechirildi")
        return {"ok": True, "changed": False}

    # Fayllari yaz
    with open(compose_path, "w", encoding="utf-8") as f:
        f.write(new_text)
    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write(new_cfg_text)

    rel_files = [os.path.relpath(compose_path, REPO_DIR),
                 os.path.relpath(cfg_path, REPO_DIR)]
    try:
        sha = git_ops.commit_app(repo, rel_files, app_name, old_version, new_version)
        git_ops.push(repo)
    except Exception as e:
        git_ops.discard_local(repo)
        logger.error(f"Push xetasi ({app_name}): {e}")
        db.add_history(app_name, "push", old_version, new_version,
                       result="error", details=str(e))
        notifications.push_error(app_name, str(e))
        raise RuntimeError(f"Push alinmadi: {e}")

    logger.info(f"{app_name}: yenilEndI {old_version} -> {new_version} (commit {sha})")
    db.add_history(app_name, "update", old_version, new_version,
                   result="success", details=", ".join(changed), commit_sha=sha)
    db.upsert_app(app_name, version=new_version,
                  tipi_version=new_cfg.get("tipi_version", 0),
                  latest_version=None, update_type=None, status="ok", error=None)
    notifications.push_done(app_name, old_version, new_version)
    return {"ok": True, "changed": True, "commit": sha}


def revert(hid):
    """History sehifesinden 'Revert': commit_sha-ni git revert + push."""
    h = db.get_history(hid)
    if not h:
        raise RuntimeError("Yazida tapilmadi")
    if not h.get("commit_sha"):
        raise RuntimeError("Bu yazida commit SHA yoxdur, revert mumkun deyil")
    repo = git_ops.ensure_repo()
    new_sha = git_ops.revert_commit(repo, h["commit_sha"])
    db.add_history(h["app"] or "", "revert", h.get("new", ""), h.get("old", ""),
                   result="success", details=f"revert {h['commit_sha']}", commit_sha=new_sha)
    notifications.send(f"Revert edildi: {h['app']} ({h['commit_sha']} -> {new_sha})")
    return {"ok": True, "commit": new_sha}


# ------------------------------------------------------------------


def _ignored_list(row):
    try:
        v = row.get("ignored_services")
        return set(json.loads(v)) if v else set()
    except (json.JSONDecodeError, TypeError):
        return set()


def _now():
    import time
    return time.strftime("%Y-%m-%d %H:%M:%S")
