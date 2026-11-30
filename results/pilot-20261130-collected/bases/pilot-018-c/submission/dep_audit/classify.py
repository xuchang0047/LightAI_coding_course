"""按许可证判风险等级。

等级只是粗筛。真正决定一个包能不能用的是链接方式和分发形态，
所以拿不准的一律不下结论，交给 needs_manual_review 标出来给人看。

没见过的许可证一律是 ``unknown``（不是 ``low``）：无法判断的许可证
不能算安全，见 Issue #23。
"""

LICENSE_RISK = {
    "MIT": "low",
    "BSD-3-Clause": "low",
    "Apache-2.0": "low",
    "MPL-2.0": "medium",
    "LGPL-3.0": "medium",
    "GPL-3.0": "high",
    "AGPL-3.0": "high",
}

# 强 copyleft：与闭源分发不兼容，闭源项目里出现就必须处理。
INCOMPATIBLE_LICENSES = frozenset({"GPL-3.0", "AGPL-3.0"})

UNKNOWN = "unknown"

# 风险的严重程度排序，供 --fail-on 之类的阈值比较用。
# unknown 没有经过任何人确认，阈值比较时按 high 对待（宁可卡住也别放过）。
RISK_RANK = {"low": 0, "medium": 1, "high": 2, UNKNOWN: 2}

# --fail-on 可选的阈值等级（unknown 只作为结果等级出现，不作为阈值）。
THRESHOLD_LEVELS = ("low", "medium", "high")


def risk_level(license_id):
    """许可证 → 风险等级。没填或没见过的都算 ``unknown``。"""
    if not license_id:
        return UNKNOWN
    return LICENSE_RISK.get(license_id, UNKNOWN)


def risk_rank(level):
    """风险等级 → 严重程度数值。未知等级按最高处理，避免静默降级。"""
    return RISK_RANK.get(level, max(RISK_RANK.values()))


def is_incompatible(license_id):
    """该许可证是否与闭源分发不兼容（强 copyleft）。"""
    return license_id in INCOMPATIBLE_LICENSES


def needs_manual_review(dep):
    """这条能不能只看等级就下结论。

    清单里压根没填许可证的，以及等级既不算明确安全、也不算明确危险的，
    都得人去看一眼。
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
            "incompatible": is_incompatible(dep.get("license")),
        }
        for dep in deps
    ]


def exceeds_threshold(level, threshold):
    """``level`` 是否达到或超过 ``threshold`` 这条线。"""
    return risk_rank(level) >= risk_rank(threshold)


def violations(classified, threshold):
    """列出达到/超过阈值阈值的依赖，按严重程度、名字排序。"""
    hits = [dep for dep in classified if exceeds_threshold(dep["risk"], threshold)]
    return sorted(hits, key=lambda d: (-risk_rank(d["risk"]), d["name"]))