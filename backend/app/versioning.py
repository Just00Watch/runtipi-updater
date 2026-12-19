import re
from functools import lru_cache

# Strict stabil semver: X.Y.Z / vX.Y.Z
SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
# Versiya + istechne eksli (suffix): 1.2.3-alpine, v10.8.3-ls123 ...
VER_SUFFIX_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(-[A-Za-z0-9][A-Za-z0-9._]*)?$")


@lru_cache(maxsize=8192)
def parse_version(tag):
    """Stabil semver tagini (maj, min, pat) tuple qaytarir; diger hallarda None.

    Skip edilir: latest, nightly, dev, rc*, beta*, alpha*, 1.2, 16, sha-deyerleri.
    """
    if not tag:
        return None
    m = SEMVER_RE.match(str(tag).strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


@lru_cache(maxsize=8192)
def tag_flavor(tag):
    """Tagin flavor (suffix) hissesini qaytarir: '1.2.3-alpine' -> '-alpine', '1.2.3' -> ''.

    Versiya deyilse None qaytarir (latest, nightly, 16 v.s.).
    """
    if not tag:
        return None
    m = VER_SUFFIX_RE.match(str(tag).strip())
    if not m:
        return None
    return m.group(4) or ""


def is_stable(tag):
    return parse_version(tag) is not None


def parse_version_base(tag):
    """Versionu suffix ile birlikde parse edir: '1.2.3-alpine' -> (1, 2, 3)."""
    if not tag:
        return None
    m = VER_SUFFIX_RE.match(str(tag).strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def classify_update(current_tag, new_tag):
    """current -> new deyishikliyi klasifikasiya edir: major/minor/patch.

    Suffix flavor versiyalarda (1.2.3-alpine) baza versiyasi muqayise edilir.
    new <= current olsa None qaytarir (yeni deyil).
    """
    cur = parse_version_base(current_tag)
    new = parse_version_base(new_tag)
    if cur is None or new is None:
        return None
    if new <= cur:
        return None
    if new[0] > cur[0]:
        return "major"
    if new[1] > cur[1]:
        return "minor"
    return "patch"


def pick_new_tag(current_tag, tags):
    """Movcud tag siyahisindan cari tag ucun en yeni uygun versiyani sechir.

    Qaydalar:
      - Cari tag versiyali deyilse (latest, nightly, '16') -> None (izlene bilmez)
      - Yalniz stabil semver tagler (X.Y.Z, vX.Y.Z) hesablanir
      - Eyni flavor (suffix) sherti: '-alpine' cari ise '-alpine' ile biten yeni versiya
      - rc/beta/alpha ve shexsiz tagler hech vaxt sechilmir
    """
    cur_flavor = tag_flavor(current_tag)
    if cur_flavor is None:
        return None
    best = None
    best_v = None
    for t in tags or []:
        v = parse_version_base(t)
        if v is None:
            continue
        if tag_flavor(t) != cur_flavor:
            continue
        if classify_update(current_tag, t) is None:
            continue
        if best_v is None or v > best_v:
            best, best_v = t, v
    return best
