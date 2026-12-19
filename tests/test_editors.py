import os
import json

from app import editors

COMPOSE = """\
# Main app service
services:
  app:
    image: ghcr.io/author/myapp:1.2.3  # main image
    environment:
      - SECRET=CHANGE_ME_DONT_TOUCH
      - TOKEN=${EXTERNAL_VAR}
  db:
    image: postgres:16-alpine
    ports:
      - "5432:5432"
"""


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


# ---------- compose editing (ruamel) ----------


def test_compose_update_preserves_comments_and_format(tmp_path):
    p = _write(tmp_path, "docker-compose.yml", COMPOSE)
    text = open(p, encoding="utf-8").read()
    new_text, changed = editors.update_compose_text(p, text, {"app": "1.3.0"})

    assert changed == ["app"]
    assert "ghcr.io/author/myapp:1.3.0" in new_text
    # serhler saxlanilir
    assert "# Main app service" in new_text
    assert "# main image" in new_text
    # placeholders / env toxunulmayib
    assert "CHANGE_ME_DONT_TOUCH" in new_text
    assert "${EXTERNAL_VAR}" in new_text
    # diger servis toxunulmayib
    assert "postgres:16-alpine" in new_text
    # girinti ve format
    assert 'image: ghcr.io/author/myapp:1.3.0  # main image' in new_text


def test_compose_update_tagless_image(tmp_path):
    text = "services:\n  app:\n    image: nginx\n"
    new_text, changed = editors.update_compose_text(
        "docker-compose.yml", text, {"app": "1.25.3"})
    assert changed == ["app"]
    assert "nginx:1.25.3" in new_text


def test_compose_validation(tmp_path):
    ok, _ = editors.validate_compose_text(COMPOSE)
    assert ok
    ok, err = editors.validate_compose_text("services: [unclosed")
    assert not ok and err


def test_json_compose_support(tmp_path):
    text = json.dumps({
        "services": {
            "app": {"image": "quay.io/org/app:1.0.0"},
            "db": {"image": "postgres:16-alpine"},
        }
    }, indent=2)
    new_text, changed = editors.update_compose_text(
        "docker-compose.json", text, {"app": "1.1.0"})
    assert changed == ["app"]
    data = json.loads(new_text)
    assert data["services"]["app"]["image"] == "quay.io/org/app:1.1.0"
    assert data["services"]["db"]["image"] == "postgres:16-alpine"


# ---------- config.json editing ----------


def test_config_update_fields():
    cfg = {
        "name": "myapp",
        "available_for": "amd64,arm64",
        "version": "1.2.3",
        "tipi_version": 7,
        "updated_at": 1700000000000,
        "short_desc": "Test",
        "source": "https://github.com/x/y",
    }
    new = editors.update_config(cfg, "1.3.0")
    assert new["version"] == "1.3.0"
    assert new["tipi_version"] == 8
    assert new["updated_at"] > 1700000000000
    # diger saeler deyishmez
    assert new["name"] == "myapp"
    assert new["short_desc"] == "Test"
    assert new["source"] == "https://github.com/x/y"


def test_config_no_updated_at_field():
    cfg = {"name": "x", "version": "0.1.0", "tipi_version": 1}
    new = editors.update_config(cfg, "0.2.0")
    assert "updated_at" not in new


def test_config_validation():
    ok, _ = editors.validate_config_text('{"a": 1}')
    assert ok
    ok, err = editors.validate_config_text('{"a": }')
    assert not ok


# ---------- helpers ----------


def test_main_service_detection():
    assert editors.main_service(["app", "db"], "app") == "app"
    assert editors.main_service(["web", "db"], "app") == "web"
    assert editors.main_service([], "app") is None


def test_with_tag():
    assert editors.with_tag("nginx:1.2", "3.0") == "nginx:3.0"
    assert editors.with_tag("nginx", "3.0") == "nginx:3.0"
    assert editors.with_tag("localhost:5000/app:1.0", "2.0") == "localhost:5000/app:2.0"


def test_find_compose_path(tmp_path):
    p = tmp_path / "app1"
    p.mkdir()
    assert editors.find_compose_path(str(p)) is None
    (p / "docker-compose.yml").write_text("services: {}\n")
    assert editors.find_compose_path(str(p)).endswith("docker-compose.yml")
