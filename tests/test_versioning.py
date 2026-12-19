from app import versioning


# ---------- parse_version ----------


def test_stable_semver():
    assert versioning.parse_version("1.2.3") == (1, 2, 3)
    assert versioning.parse_version("v1.2.3") == (1, 2, 3)
    assert versioning.parse_version("10.8.3") == (10, 8, 3)


def test_non_stable_tags_are_rejected():
    for t in ("latest", "nightly", "dev", "16", "1.2", "sha-abc123",
              "1.2.3-rc1", "v2.0.0-beta.4", "", None, "edge"):
        assert versioning.parse_version(t) is None, t


# ---------- tag_flavor ----------


def test_flavor_suffixes():
    assert versioning.tag_flavor("1.2.3") == ""
    assert versioning.tag_flavor("1.2.3-alpine") == "-alpine"
    assert versioning.tag_flavor("10.8.3-ls123") == "-ls123"
    assert versioning.tag_flavor("v2.0.0") == ""
    assert versioning.tag_flavor("latest") is None


# ---------- classify_update ----------


def test_classify_patch_minor_major():
    assert versioning.classify_update("1.2.3", "1.2.4") == "patch"
    assert versioning.classify_update("1.2.3", "1.3.0") == "minor"
    assert versioning.classify_update("1.2.3", "2.0.0") == "major"
    assert versioning.classify_update("1.2.3", "1.2.3") is None
    assert versioning.classify_update("2.0.0", "1.9.9") is None  # eski versiya


# ---------- pick_new_tag ----------


def test_pick_new_tag_basic():
    tags = ["1.2.3", "1.2.4", "1.3.0", "2.0.0", "latest", "nightly"]
    assert versioning.pick_new_tag("1.2.3", tags) == "2.0.0"


def test_pick_new_tag_keeps_flavor():
    tags = ["1.2.3-alpine", "1.2.4-alpine", "1.3.0", "1.3.0-alpine"]
    assert versioning.pick_new_tag("1.2.3-alpine", tags) == "1.3.0-alpine"


def test_pick_new_tag_not_trackable_current():
    # latest / versiyasiz cari tag -> izlene bilmez
    assert versioning.pick_new_tag("latest", ["1.2.3", "1.3.0"]) is None
    assert versioning.pick_new_tag("16", ["16.0.1", "17.0.0"]) is None


def test_pick_new_tag_skips_prerelease():
    tags = ["1.2.3", "1.3.0-rc1", "1.3.0-beta2", "1.3.0-alpha1", "1.3.0"]
    assert versioning.pick_new_tag("1.2.3", tags) == "1.3.0"


def test_pick_new_tag_no_candidate():
    tags = ["1.2.3", "1.2.2", "1.0.0"]
    assert versioning.pick_new_tag("1.2.3", tags) is None


def test_pick_new_tag_v_prefix_flavor():
    tags = ["v1.2.3", "v1.2.4", "v1.3.0-rc1"]
    assert versioning.pick_new_tag("v1.2.3", tags) == "v1.2.4"
