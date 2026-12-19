import os
import time
import json
import threading
import re

import requests

from . import versioning, logger
from .config import (
    REGISTRY_CACHE_TTL,
    REGISTRY_DELAY,
    REGISTRY_TIMEOUT,
    REGISTRY_MAX_TAGS,
    REGISTRY_RETRIES,
    REGISTRY_PAGE_SIZE,
)

_cache = {}
_cache_lock = threading.Lock()


def parse_image(image):
    """image stringini parcalayir: (registry, repo, tag).

    Numeune: nginx:1.25 -> docker.io/library/nginx; ghcr.io/a/b:2.0 -> ghcr.io/a/b
    """
    if not image or not isinstance(image, str):
        return None
    s = image.strip().split("@")[0]
    if not s:
        return None
    repo, tag = s, None
    i = s.rfind(":")
    if i != -1:
        tail = s[i + 1:]
        if "/" not in tail and tail != "":
            repo, tag = s[:i], tail
    parts = repo.split("/")
    if len(parts) == 1:
        registry = "docker.io"
        repo = "library/" + parts[0]
    elif "." in parts[0] or ":" in parts[0] or parts[0] in ("ghcr.io", "quay.io", "lscr.io"):
        registry = parts[0]
        repo = "/".join(parts[1:])
    else:
        registry = "docker.io"
    if not repo:
        return None
    return {"registry": registry, "repo": repo, "tag": tag}


def changelog_url(info):
    if not info:
        return None
    reg, repo = info["registry"], info["repo"]
    if reg == "ghcr.io":
        return f"https://github.com/{repo}/releases"
    if reg == "lscr.io":
        name = repo.split("/")[-1]
        return f"https://github.com/linuxserver/docker-{name}/releases"
    if reg == "quay.io":
        return f"https://quay.io/repository/{repo}?tab=tags"
    if reg == "docker.io":
        return f"https://hub.docker.com/r/{repo}/tags"
    return None


def _auth_from_header(header):
    realm = re.search(r'realm="([^"]+)"', header or "")
    service = re.search(r'service="([^"]+)"', header or "")
    if not realm:
        return None, None
    return realm.group(1), service.group(1) if service else None


def _get_token(registry, repo, www_auth, settings):
    realm, service = _auth_from_header(www_auth)
    if not realm:
        return None
    params = {"scope": f"repository:{repo}:pull"}
    if service:
        params["service"] = service
    auth = None
    if registry == "docker.io" and settings.get("docker_hub_username") and settings.get("docker_hub_token"):
        auth = (settings["docker_hub_username"], settings["docker_hub_token"])
    r = requests.get(realm, params=params, auth=auth, timeout=REGISTRY_TIMEOUT)
    r.raise_for_status()
    data = r.json()
    return data.get("token") or data.get("access_token")


def _next_link(base, link_header):
    if not link_header:
        return None
    for part in link_header.split(","):
        seg = part.strip()
        if 'rel="next"' in seg:
            url = seg.split(";")[0].strip().lstrip("<").rstrip(">")
            if url.startswith("http"):
                return url
            return base + url
    return None


def _fetch_tags(info, settings):
    registry, repo = info["registry"], info["repo"]
    base = "https://registry-1.docker.io" if registry == "docker.io" else f"https://{registry}"
    url = f"{base}/v2/{repo}/tags/list?n={REGISTRY_PAGE_SIZE}"
    tags, token, tried_auth = [], None, False

    for attempt in range(REGISTRY_RETRIES):
        try:
            url = f"{base}/v2/{repo}/tags/list?n={REGISTRY_PAGE_SIZE}"
            tags = []
            while url and len(tags) < REGISTRY_MAX_TAGS:
                headers = {"Accept": "application/json"}
                if token:
                    headers["Authorization"] = f"Bearer {token}"
                r = requests.get(url, headers=headers, timeout=REGISTRY_TIMEOUT)
                if r.status_code in (401, 403) and not tried_auth:
                    token = _get_token(registry, repo, r.headers.get("WWW-Authenticate"), settings)
                    tried_auth = True
                    continue
                if r.status_code == 404:
                    raise RuntimeError(f"'{repo}' reposu {registry} uzerinde tapilmadi")
                if r.status_code == 429:
                    raise RuntimeError(f"{registry}: rate limit (429). Bir az sonra yeniden cehd edin")
                r.raise_for_status()
                data = r.json()
                tags.extend(t for t in (data.get("tags") or []) if t)
                url = _next_link(base, r.headers.get("Link"))
            return tags
        except (requests.ConnectionError, requests.Timeout) as e:
            if attempt == REGISTRY_RETRIES - 1:
                raise RuntimeError(f"{registry} ilke elaqe alinmadi: {e}") from e
            time.sleep(2 * (attempt + 1))  # backoff
        except RuntimeError:
            raise
        except Exception as e:
            if attempt == REGISTRY_RETRIES - 1:
                raise RuntimeError(f"{registry} sorqusu xeta verdi: {e}") from e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{registry}: tagler oxunmadi")


def list_tags(info, settings, force=False):
    """Registryden butun tagleri getirir (1 saat cache + retry + rate limit gecikmesi)."""
    key = f"{info['registry']}/{info['repo']}"
    now = time.time()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and not force and now - cached[0] < REGISTRY_CACHE_TTL:
            return cached[1]
    tags = _fetch_tags(info, settings)
    with _cache_lock:
        _cache[key] = (now, tags)
    time.sleep(REGISTRY_DELAY)
    logger.info(f"Registry: {key} uchun {len(tags)} tag oxundu")
    return tags
