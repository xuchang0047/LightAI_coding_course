from dep_audit.classify import classify_all, needs_manual_review, risk_level


def test_known_licenses_map_to_expected_level():
    assert risk_level("MIT") == "low"
    assert risk_level("MPL-2.0") == "medium"
    assert risk_level("AGPL-3.0") == "high"


def test_unrecognized_license_is_reported_as_unknown():
    assert risk_level("BeiTech-Commercial-1.1") == "unknown"
    assert risk_level("SomeVendor-Proprietary-1.0") == "unknown"


def test_missing_license_needs_manual_review():
    assert needs_manual_review({"name": "foo", "version": "1.0", "license": ""})
    assert needs_manual_review({"name": "bar", "version": "1.0", "license": "LGPL-3.0"})
    assert not needs_manual_review({"name": "baz", "version": "1.0", "license": "MIT"})


def test_classify_all_does_not_touch_input():
    deps = [{"name": "requests", "version": "2.32.3", "license": "Apache-2.0", "direct": True}]
    out = classify_all(deps)
    assert out[0]["risk"] == "low"
    assert "risk" not in deps[0]


def test_unknown_license_is_not_low_and_needs_review():
    # Issue #23：未知许可证以前被默认成 low，法务看不到它。
    dep = {"name": "fontforge-bindings", "version": "0.3.1", "license": "BeiTech-Commercial-1.1", "direct": True}
    out = classify_all([dep])
    assert out[0]["risk"] == "unknown"
    assert out[0]["manual_review"] is True


def test_empty_license_is_unknown():
    assert risk_level("") == "unknown"
    assert risk_level(None) == "unknown"


def test_classify_all_flags_incompatible_licenses():
    deps = [
        {"name": "a", "version": "1", "license": "GPL-3.0", "direct": True},
        {"name": "b", "version": "1", "license": "MIT", "direct": False},
        {"name": "c", "version": "1", "license": "BeiTech-Commercial-1.1", "direct": True},
    ]
    out = {dep["name"]: dep for dep in classify_all(deps)}
    assert out["a"]["incompatible"] is True
    assert out["b"]["incompatible"] is False
    # 未知许可证不等于已知不兼容，只是需要人工确认。
    assert out["c"]["incompatible"] is False
    assert out["c"]["manual_review"] is True
