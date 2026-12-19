import os

# /data - davamiyyet (DB, repo, lock, loglar)
DATA_DIR = os.environ.get("DATA_DIR", "/data")
REPO_DIR = os.path.join(DATA_DIR, "repo")
DB_PATH = os.path.join(DATA_DIR, "tipi-store-updater.db")
LOCK_PATH = os.path.join(DATA_DIR, "check.lock")
LOG_PATH = os.path.join(DATA_DIR, "app.log")

# Sifreleme acari (muqavitedir). Set edilmeshshe dev rejiminde /data/.secret_key yaradilir.
SECRET_KEY = os.environ.get("SECRET_KEY", "")
# Tek admin istifadecinin sifresi
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")

PORT = int(os.environ.get("PORT", "8080"))

# Registry sorutlari
REGISTRY_CACHE_TTL = int(os.environ.get("REGISTRY_CACHE_TTL", "3600"))  # 1 saat
REGISTRY_DELAY = float(os.environ.get("REGISTRY_DELAY", "0.5"))          # sorular arasi gecikme
REGISTRY_TIMEOUT = 20
REGISTRY_MAX_TAGS = 2000
REGISTRY_RETRIES = 3
REGISTRY_PAGE_SIZE = 100

# Kohnelock muddeti (2 saatdan kohne lock birinci hisse elirik)
STALE_LOCK_SECONDS = 7200

# Statik frontend qovlugu (Faza 2-de bir konteynerde servis edilir)
STATIC_DIR = os.environ.get("STATIC_DIR", "/app/frontend")
