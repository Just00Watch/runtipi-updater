# Tipi Store Updater

Runtipi app store-unu (GitHub repoda) avtomatik güncəl saxlayan self-hosted veb tətbiq. Repodakı `apps/<app-name>/{config.json, docker-compose.yml, metadata/}` strukturu oxunur, Docker imic versiyaları registry-lərdən (Docker Hub, ghcr.io, lscr.io, quay.io) yoxlanılır, yeniləmələr təhlükəsiz tətbiq edilir və GitHub-a push olunur.

## Xüsusiyyətlər

- Registry HTTP API v2 (anonim token axını), 1 saat cache + retry/backoff
- Yalnız stabil semver taglər (`X.Y.Z`, `vX.Y.Z`); `latest/nightly/rc/beta/alpha` skip; cari tagin **flavor**-ı saxlanılır (`-alpine`, `-ls123`)
- Patch / Minor / Major klassifikasiyası — **major heç vaxt auto-push olunmur**
- `config.json` + `docker-compose.yml` redaktəsi **ruamel.yaml** ilə (şərhlər və format saxlanılır), `CHANGE_ME_*` / `${VARS}` toxunulmadan qalır
- Validasiya xətasında rollback, push xətasında tam error göstərilməsi
- Rejimlər: **Avtomatik push** / **Təsdiq tələb olunur** (defolt)
- Per-app parametrlər: izləmə, pin, auto/manual, servisləri ignore etmək
- Dry-run, lock fayl, Telegram bildirişləri, canlı log (SSE), git revert
- Dark / light tema, tam Azərbaycan dili UI

## Quraşdırma (Docker Compose)

```bash
git clone <bu-repo> tipi-store-updater && cd tipi-store-updater
cp .env.example .env
nano .env    # SECRET_KEY=$(openssl rand -hex 32) və ADMIN_PASSWORD təyin edin
docker compose up -d --build
```

UI: `http://<server-ip>:8080` → `.env`-dəki `ADMIN_PASSWORD` ilə giriş.

Data `/data`-da saxlanılır (compose `./data` volume): SQLite baza, repo klonu, loglar, lock faylı.

## GitHub Token (scope)

**Fine-grained Personal Access Token** (tövsiyə olunur):

- **Repository access:** yalnız store reponuz (single repository)
- **Permissions:** `Contents: Read and write` — başqa heç nə lazım deyil
- Token yalnız push üçün istifadə olunur, şifrələnmiş (Fernet, `SECRET_KEY`-dən törəmiş) şəkildə SQLite-da saxlanılır, UI və loglarda maskalanır

Klassik token istifadə edirsinizsə: `repo` scope kifayətdir.

## Environment dəyişənləri

| Dəyişən | Mənası |
|---|---|
| `SECRET_KEY` | Token şifrələmə + session (mecburi, `openssl rand -hex 32`) |
| `ADMIN_PASSWORD` | UI admin şifrəsi (mecburi) |
| `TZ` | Saat qurşaqı (defolt `Asia/Baku`) |
| `DATA_DIR` | Data qovluğu (defolt `/data`) |
| `REGISTRY_CACHE_TTL` | Registry cache (ms, defolt 3600) |
| `REGISTRY_DELAY` | Registry sorğuları arası gecikmə (saniyə, defolt 0.5) |

## Reverse proxy / şəbəkə

### Nginx Proxy Manager

1. NPM-də yeni Proxy Host: domain `updater.example.com`, forward `tipi-store-updater:8080`
2. SSL tab → *Request a new certificate* (Let's Encrypt), *Force SSL* aktivləşdirin
3. Compose şəbəkəsini NPM ilə bölüşün:

```yaml
services:
  tipi-store-updater:
    networks: [npm]
networks:
  npm:
    external: true   # NPM-in şəbəkə adı
```

WebSocket/SSE üçün əlavə parametr lazım deyil (standard proxy kifayətdir; "Web Sockets Support" açıq olsun).

### Tailscale

Konteyner host-da işləyirsə, heç bir konfiqurasiya lazım deyil: Tailscale şəbəkəsində `http://<host-tailscale-ip>:8080` açın. Konteyneri birbaşa Tailscale-ə qoşmaq üçün compose-ə əlavə edin:

```yaml
  tipi-store-updater:
    # ... yuxarıdakı kimi
    hostname: tipi-updater
```

və [Tailscale container](https://tailscale.com/kb/1272/tailscale-in-docker) ilə eyni şəbəkədə işə salın, sonra `http://tipi-updater:8080` üzərindən daxil olun. İnternetə ümumiyyətlə açılmağa ehtiyac yoxdur.

## Development

```bash
# Backend
pip install -r requirements.txt
DATA_DIR=./data SECRET_KEY=dev ADMIN_PASSWORD=dev python -m uvicorn app.main:app --port 8080

# Frontend (başqa terminalda, /api proxy 8080-ə)
cd frontend && npm install && npm run dev

# Testlər
python -m pytest -q
```

## Təhlükəsizlik qeydləri

- Push uğursuzluqda (məs. secret scanning) tam xəta UI-da göstərilir, sonsuz retry yoxdur
- Heç vaxt force-push / history rewrite olunmur; revert `git revert` ilə edilir
- Lock faylı eyni anda iki yoxlamanın işləməsini blokladaır
- Repodan yalnız `apps/` içindəki fayllara toxunulur
