from app import registry


def test_parse_image_variants():
    assert registry.parse_image("nginx:1.25") == {
        "registry": "docker.io", "repo": "library/nginx", "tag": "1.25"}
    assert registry.parse_image("ghcr.io/author/app:2.3.1") == {
        "registry": "ghcr.io", "repo": "author/app", "tag": "2.3.1"}
    assert registry.parse_image("lscr.io/linuxserver/nginx:1.27.0-ls1") == {
        "registry": "lscr.io", "repo": "linuxserver/nginx", "tag": "1.27.0-ls1"}
    assert registry.parse_image("quay.io/org/app:v2.3.1") == {
        "registry": "quay.io", "repo": "org/app", "tag": "v2.3.1"}
    assert registry.parse_image("myimage") == {
        "registry": "docker.io", "repo": "library/myimage", "tag": None}


def test_parse_image_digest_and_port():
    info = registry.parse_image("nginx@sha256:abc123")
    assert info["tag"] is None
    info = registry.parse_image("localhost:5000/app:1.0")
    assert info["registry"] == "localhost:5000"
    assert info["repo"] == "app"


def test_changelog_urls():
    assert registry.changelog_url({"registry": "ghcr.io", "repo": "a/b"}) == \
        "https://github.com/a/b/releases"
    assert registry.changelog_url({"registry": "docker.io", "repo": "library/nginx"}) == \
        "https://hub.docker.com/r/library/nginx/tags"
    assert registry.changelog_url({"registry": "lscr.io", "repo": "linuxserver/nginx"}) == \
        "https://github.com/linuxserver/docker-nginx/releases"
