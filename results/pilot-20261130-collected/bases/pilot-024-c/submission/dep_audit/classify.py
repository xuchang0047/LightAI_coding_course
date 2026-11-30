"""按许可证判风险等级。

等级只是粗筛。真正决定一个包能不能用的是链接方式和分发形态，
所以拿不准的一律不下结论，交给 needs_manual_review 标出来给人看。

注意：清单里出现未知许可证时，绝不能默认成 ``low``。以前默认成 ``low``，
导致 ``BeiTech-Commercial-1.1`` 这类厂商自定义许可证在报告里被当成安全项
（Issue #23）。现在未知许可证一律判 ``unknown`` 并要求人工确认。
"""

UNKNOWN = "unknown"

LICENSE_RISK = {
    "MIT": "low",
    "BSD-3-Clause": "low",
    "Apache-2.0": "low",
    "MPL-2.0": "medium",
    "LGPL-3.0": "medium",
    "GPL-3.0": "high",
    "AGPL-3.0": "high",
}

# 与闭源分发不兼容的许可证（强/弱 copyleft 都得人看过链接方式才能定）。
INCOMPATIBLE_LICENSES = frozenset({"GPL-3.0", "AGPL-3.0", "LGPL-3.0"})


def risk_level(license_id):
    """许可证 → 风险等级。没填或没见过的许可证都返回 ``unknown``。"""
    if not license_id:
        return UNKNOWN
    return LICENSE_RISK.get(license_id, UNKNOWN)


def is_incompatible(license_id):
    """这个许可证是否与闭源分发不兼容。未知许可证不在此列，单独走人工确认。"""
    return license_id in INCOMPATIBLE_LICENSES


def needs_manual_review(dep):
    """这条能不能只看等级就下结论。

    清单里压根没填许可证的，以及等级既不算明确安全、也不算明确危险的，
    都得人去看一眼。未知许可证同样落在这里。
    """
    license_id = dep.get("license")
    if not license_id:
        return True
    return risk_level(license_id) not in ("low", "high")


def classify_all(deps):
    """给每条依赖补上 risk / manual_review / incompatible，返回新列表，不动传进来的那份。"""
    return [
        {
            **dep,
            "risk": risk_level(dep["license"]),
            "manual_review": needs_manual_review(dep),
            "incompatible": is_incompatible(dep["license"]),
        }
        for dep in deps
    ]