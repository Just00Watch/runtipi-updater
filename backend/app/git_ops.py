import os

from git import Repo, Actor

from . import logger
from .config import REPO_DIR, DATA_DIR
from .db import get_settings


def _repo_url():
    s = get_settings()
    url = (s.get("repo_url") or "").strip()
    if not url:
        raise RuntimeError("Repo URL konfiqurasiya edilmeyib (Ayarlar sehifesi)")
    if not url.endswith(".git"):
        url = url.rstrip("/") + ".git"
    # get_settings() secretleri onsuz da deshifre edib qaytarir
    token = s.get("github_token") or ""
    logger.add_secret(token)
    if token and "github.com" in url and "@" not in url:
        url = url.replace("https://", f"https://x-access-token:{token}@", 1)
    return url


def _branch():
    return (get_settings().get("branch") or "main").strip() or "main"


def ensure_repo():
    """Reponu /data/repo altinda klonlayir ve ya yenilayir (fetch + reset, history teyin edilmir)."""
    branch = _branch()
    if os.path.isdir(os.path.join(REPO_DIR, ".git")):
        repo = Repo(REPO_DIR)
        repo.git.remote("set-url", "origin", _repo_url())
        repo.git.fetch("origin", branch)
        repo.git.checkout(branch)
        repo.git.reset("--hard", f"origin/{branch}")
    else:
        os.makedirs(DATA_DIR, exist_ok=True)
        logger.info(f"Repo klonlanir: {_branch()} branch")
        repo = Repo.clone_from(_repo_url(), REPO_DIR, branch=branch)
    logger.info(f"Repo hazirdir: {repo.head.commit.hexsha[:8]}")
    return repo


def checkout_files(repo, paths):
    repo.git.checkout("--", *paths)


def commit_app(repo, files, app_name, old, new):
    """Bir app ucun bir commit yaradir: 'update <app>: <old> -> <new>'."""
    s = get_settings()
    actor = Actor(
        s.get("git_author_name") or "Tipi Store Updater",
        s.get("git_author_email") or "updater@tipi.local",
    )
    repo.git.add(*files)
    msg = f"update {app_name}: {old} -> {new}"
    repo.index.commit(msg, author=actor, committer=actor)
    return repo.head.commit.hexsha[:8]


def push(repo):
    """Uzaq repoya push (force yox, history yazilmir)."""
    branch = _branch()
    repo.git.remote("set-url", "origin", _repo_url())
    repo.git.push("origin", branch)
    logger.info(f"Push tamamlandi ({branch})")


def verify_push_access(repo):
    """Push icazesini yoxlayir (dry-run: hech bir shey gondermir)."""
    branch = _branch()
    repo.git.remote("set-url", "origin", _repo_url())
    repo.git.push("--dry-run", "origin", f"refs/heads/{branch}:refs/heads/{branch}")
    return True


def discard_local(repo):
    """Commit/push ugursuzluqda lokal veziyyeti origin-e qaytarir (rollback)."""
    branch = _branch()
    try:
        repo.git.reset("--hard", f"origin/{branch}")
        repo.git.clean("-fd")
    except Exception as e:
        logger.warning(f"Rollback xetasi: {e}")


def revert_commit(repo, sha):
    """git revert + push (history yeniden yazilmir)."""
    branch = _branch()
    repo.git.revert("--no-edit", sha)
    push(repo)
    new_sha = repo.head.commit.hexsha[:8]
    logger.info(f"Revert tamamlandi: {sha} -> {new_sha}")
    return new_sha
