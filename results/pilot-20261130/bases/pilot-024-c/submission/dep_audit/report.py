"""把分级结果渲染成 Markdown / JSON 报告。"""
import json

from . import __version__
from .classify import UNKNOWN, is_incompatible

# 渲染顺序按危险程度从高到低；SEVERITY 里没有的等级排在最后，避免直接 KeyError。
# unknown 排在 high 之后：无法判断的许可证不能当成安全项，但也不假装它是确定的高风险。
SEVERITY = {"high": 0, UNKNOWN: 1, "medium": 2, "low": 3}
LABEL = {
    "high": "高风险",
    "medium": "需评估",
    "low": "低风险",
    UNKNOWN: "未知许可证",
}
# 写进 JSON 用的机器可读等级顺序，按严重程度从高到低。
RISK_ORDER = ("high", UNKNOWN, "medium", "low")


def group_by_risk(classified):
    """等级 → 该等级下的依赖列表。"""
    groups = {}
    for dep in classified:
        groups.setdefault(dep["risk"], []).append(dep)
    return groups


def _ordered_levels(groups):
    return sorted(groups, key=lambda level: (SEVERITY.get(level, 99), level))


def _incompatible(dep):
    """这条是否许可证不兼容。

    classify_all 会带上 incompatible 字段；如果调用方自己拼了分级结果（测试、
    外部集成），就按 license 现算一次，免得直接 KeyError。
    """
    if "incompatible" in dep:
        return dep["incompatible"]
    return is_incompatible(dep.get("license"))


def _license_text(dep):
    """清单里 license 可能是空串，直接渲染会变成空白，这里给个占位。"""
    return dep.get("license") or "清单未填"


def _summary(classified):
    groups = group_by_risk(classified)
    return {
        "total": len(classified),
        "by_risk": {level: len(groups[level]) for level in RISK_ORDER if level in groups},
        "manual_review": sum(1 for dep in classified if dep["manual_review"]),
        "incompatible": sum(1 for dep in classified if _incompatible(dep)),
    }


def _sorted(classified):
    return sorted(classified, key=lambda dep: (SEVERITY.get(dep["risk"], 99), dep["name"]))


def render_markdown(project, classified):
    """渲染完整报告。"""
    groups = group_by_risk(classified)
    manual = [dep for dep in classified if dep["manual_review"]]
    incompatible = [dep for dep in classified if _incompatible(dep)]
    lines = [
        f"# {project} 依赖许可证审计",
        "",
        f"- 依赖总数：{len(classified)}",
        f"- 高风险：{len(groups.get('high', []))}",
        f"- 需评估：{len(groups.get('medium', []))}",
        f"- 未知许可证：{len(groups.get(UNKNOWN, []))}",
        f"- 低风险：{len(groups.get('low', []))}",
        f"- 需人工确认：{len(manual)}",
        f"- 不兼容许可证（GPL/AGPL/LGPL）：{len(incompatible)}",
        "",
    ]
    if not classified:
        lines.append("清单为空，没有可审计的依赖。")
        return "\n".join(lines) + "\n"

    for level in _ordered_levels(groups):
        lines.append(f"## {LABEL.get(level, level)}")
        for dep in sorted(groups[level], key=lambda d: d["name"]):
            scope = "直接" if dep["direct"] else "间接"
            lines.append(
                f"- {dep['name']} {dep['version']} — {_license_text(dep)}（{scope}依赖）"
            )
        lines.append("")

    lines.append("## 需人工确认")
    if manual:
        for dep in sorted(manual, key=lambda d: d["name"]):
            lines.append(f"- {dep['name']} {dep['version']} — {_license_text(dep)}")
    else:
        lines.append("- （无）")
    return "\n".join(lines) + "\n"


def build_json(project, classified):
    """组装 JSON 报告的数据结构（纯数据，方便测试直接比对）。"""
    deps = []
    for dep in _sorted(classified):
        deps.append(
            {
                "name": dep["name"],
                "version": dep["version"],
                "license": dep["license"],
                "direct": dep["direct"],
                "scope": "direct" if dep["direct"] else "transitive",
                "risk": dep["risk"],
                "manual_review": dep["manual_review"],
                "incompatible": _incompatible(dep),
            }
        )
    return {
        "project": project,
        "tool": {"name": "dep-audit", "version": __version__},
        "summary": _summary(classified),
        "dependencies": deps,
        # 下面两个是给 CI 直接筛的现成列表，省得用 jq 二次过滤：
        # .incompatible[] 就是许可证不兼容的那些，.manual_review[] 是要人看一遍的那些。
        "incompatible": [
            dep for dep in deps if dep["incompatible"]
        ],
        "manual_review": [
            dep for dep in deps if dep["manual_review"]
        ],
    }


def render_json(project, classified):
    """渲染 JSON 报告（UTF-8 安全，中文不转义）。"""
    return json.dumps(build_json(project, classified), ensure_ascii=False, indent=2) + "\n"