"""按许可证判风险等级。

等级只是粗筛。真正决定一个包能不能用的是链接方式和分发形态，
所以拿不准的一律不下结论，交给 needs_manual_review 标出来给人看。
"""

# 认识的风险等级。不在表里的许可证一律记作 unknown，绝不能当成低风险 ——
# 法务没见过的自定义/商业许可证，恰恰是最需要人看的那一类。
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

# 与闭源/商业分发不兼容的强 copyleft 许可证（高风险那一档）。
INCOMPATIBLE_LICENSES = frozenset({"GPL-3.0", "AGPL-3.0"})


def risk_level(license_id):
    """许可证 → 风险等级。

    没见过的许可证返回 "unknown"，由报告单独成组并交人工确认，
    不要默默归到低风险。
    """
    if not license_id:
        return UNKNOWN
    return LICENSE_RISK.get(license_id, UNKNOWN)


def is_incompatible(license_id):
    """这个许可证是否与闭源/商业分发不兼容。"""
    return license_id in INCOMPATIBLE_LICENSES


def needs_manual_review(dep):
    """这条能不能只看等级就下结论。

    清单里压根没填许可证的，见过没见过的（unknown），
    以及等级既不算明确安全、也不算明确危险的，都得人去看一眼。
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