"""按许可证判风险等级。

等级只是粗筛。真正决定一个包能不能用的是链接方式和分发形态，
所以拿不准的一律不下结论，交给 needs_manual_review 标出来给人看。

许可证不在已知表里的，绝不能当成低风险：没见过的东西就是没见过，
单独落到 unknown 一档（见 Issue #23）。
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

# 风险的严重程度排序：数值越大越严重。
# unknown 排在 medium 之后、high 之前——它不是确定的危险，但也不再是“安全”，
# 必须落到需人工确认那一栏。
RISK_RANK = {"low": 0, "medium": 1, "unknown": 2, "high": 3}

# 该等级的许可证能否直接用在闭源分发里。
#   compatible   宽松许可证，直接用没问题
#   conditional  有附加义务（弱 copyleft），要评估
#   incompatible 强 copyleft，闭源分发不兼容
#   unknown      没见过，无从判断
LICENSE_COMPATIBILITY = {
    "MIT": "compatible",
    "BSD-3-Clause": "compatible",
    "Apache-2.0": "compatible",
    "MPL-2.0": "conditional",
    "LGPL-3.0": "conditional",
    "GPL-3.0": "incompatible",
    "AGPL-3.0": "incompatible",
}


def risk_level(license_id):
    """许可证 → 风险等级。没见过的许可证返回 unknown，不再默认 low。"""
    return LICENSE_RISK.get(license_id, "unknown")


def risk_rank(level):
    """等级 → 严重程度数值。未知等级按最严重处理，避免被悄悄放过。"""
    return RISK_RANK.get(level, max(RISK_RANK.values()))


def license_compatibility(license_id):
    """许可证 → 兼容性分类。"""
    return LICENSE_COMPATIBILITY.get(license_id, "unknown")


def needs_manual_review(dep):
    """这条能不能只看等级就下结论。

    清单里压根没填许可证的，以及等级既不算明确安全、也不算明确危险的，
    都得人去看一眼。unknown（没见过的许可证）同样要人确认。
    """
    license_id = dep.get("license")
    if not license_id:
        return True
    return risk_level(license_id) not in ("low", "high")


def classify_all(deps):
    """给每条依赖补上 risk / manual_review / 兼容性字段，返回新列表，不动传进来的那份。"""
    classified = []
    for dep in deps:
        license_id = dep["license"]
        compatibility = license_compatibility(license_id)
        classified.append(
            {
                **dep,
                "risk": risk_level(license_id),
                "manual_review": needs_manual_review(dep),
                "compatibility": compatibility,
                "incompatible": compatibility == "incompatible",
            }
        )
    return classified