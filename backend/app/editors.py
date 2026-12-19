import os
import json
import time

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError


def _yaml():
    y = YAML()
    y.preserve_quotes = True
    y.width = 4096
    return y


def find_compose_path(app_dir):
    for name in ("docker-compose.yml", "docker-compose.yaml", "docker-compose.json"):
        p = os.path.join(app_dir, name)
        if os.path.isfile(p):
            return p
    return None


def parse_compose_text(text):
    return _yaml().load(text or "")


def service_images(data):
    """services -> {service_name: image_string} xeritesi qaytarir."""
    out = {}
    for name, svc in (data.get("services") or {}).items():
        img = (svc or {}).get("image")
        if isinstance(img, str) and img.strip():
            out[name] = img.strip()
    return out


def main_service(service_names, app_name):
    """Esas servisi mueyyen edir: ovelik app ile eyni adli servis, yoksa birinci servis."""
    names = list(service_names or [])
    if not names:
        return None
    if app_name in names:
        return app_name
    return names[0]


def with_tag(image_str, new_tag):
    """Sekil stringinde yalniz tagi deyishir (registry/repo saxlanilir)."""
    s = image_str.split("@")[0]
    i = s.rfind(":")
    if i > s.rfind("/"):
        return s[:i] + ":" + new_tag
    return s + ":" + new_tag


def update_compose_text(path, text, new_tags):
    """Yeni tagleri teyin edib yenilenshmis fayl metnini qaytarir.

    ruamel round-trip: shерhler, sifreler ve formatlashdirma saxlanilir.
    new_tags: {service: new_tag}. Qaytarir: (new_text, changed_services)
    """
    is_json = path.endswith(".json")
    changed = []
    if is_json:
        data = json.loads(text)
        for svc, tag in new_tags.items():
            img = data.get("services", {}).get(svc, {}).get("image")
            if isinstance(img, str):
                ni = with_tag(img, tag)
                if ni != img:
                    data["services"][svc]["image"] = ni
                    changed.append(svc)
        if changed:
            text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        return text, changed

    data = parse_compose_text(text)
    if data is None:
        return text, changed
    for svc, tag in new_tags.items():
        svc_node = (data.get("services") or {}).get(svc)
        if svc_node is None:
            continue
        img = svc_node.get("image")
        if isinstance(img, str):
            ni = with_tag(img, tag)
            if ni != img:
                svc_node["image"] = ni
                changed.append(svc)
    if changed:
        from io import StringIO

        buf = StringIO()
        _yaml().dump(data, buf)
        text = buf.getvalue()
    return text, changed


def validate_compose_text(text, is_json=False):
    try:
        if is_json:
            data = json.loads(text)
            if not isinstance(data.get("services"), (dict, type(None))):
                raise ValueError("'services' obyekt deyil")
        else:
            data = parse_compose_text(text)
            if not isinstance(data.get("services"), (dict, type(None))):
                raise ValueError("'services' obyekt deyil")
        return True, None
    except (YAMLError, ValueError, json.JSONDecodeError) as e:
        return False, str(e)


def update_config(cfg, new_version):
    """config.json-da 'version' yenilenir, 'tipi_version' +1, 'updated_at' (ms) varsa yenilenir.

    Diger butun saeler (shifreler, CHANGE_ME_*, env) toxunulmadan qalir.
    """
    cfg["version"] = new_version
    cfg["tipi_version"] = int(cfg.get("tipi_version") or 0) + 1
    if "updated_at" in cfg:
        cfg["updated_at"] = int(time.time() * 1000)
    return cfg


def validate_config_text(text):
    try:
        json.loads(text)
        return True, None
    except json.JSONDecodeError as e:
        return False, str(e)
