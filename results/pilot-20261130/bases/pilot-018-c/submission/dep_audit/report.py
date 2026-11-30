"""把分级结果渲染成 Markdown / JSON 报告。"""
import json

from .classify import is_incompatible, needs_manual_review

# 渲染顺序：未知许可证排最前（法务第一眼要看的、且最容易被漏掉的），
# 然后高风险、需评估、低风险。SEVERITY 里没有的等级排在最后，避免直接 KeyError。
SEVERITY = {"unknown": 0, "high": 1, "medium": 2, "low": 3}
LABEL = {
    "unknown": "未知许可证（需人工确认）",
    "high": "高风险",
    "medium": "需评估",
    "low": "低风险",
}

SUMMARY_KEYS = ("high", "medium", "low", "unknown")


def _manual_review(dep):
    """兼容手写的分类结果：没带 manual_review 字段就现场推一遍。"""
    if "manual_review" in dep:
        return dep["manual_review"]
    return needs_manual_review(dep)


def _incompatible(dep):
    """同上：没带 incompatible 字段就按许可证现场判。"""
    if "incompatible" in dep:
        return dep["incompatible"]
    return is_incompatible(dep.get("license"))


def group_by_risk(classified):
    """等级 → 该等级下的依赖列表。"""
    groups = {}
    for dep in classified:
        groups.setdefault(dep["risk"], []).append(dep)
    return groups


def _ordered_levels(groups):
    return sorted(groups, key=lambda level: (SEVERITY.get(level, 99), level))


def manual_review_deps(classified):
    """需要人工确认的依赖。"""
    return [dep for dep in classified if _manual_review(dep)]


def incompatible_deps(classified):
    """许可证与闭源分发不兼容的依赖。"""
    return [dep for dep in classified if _incompatible(dep)]


def summarize(classified):
    """报告里要报给法务的那几个数，统一在这里算，Markdown 和 JSON 共用。"""
    groups = group_by_risk(classified)
    counts = {key: len(groups.get(key, [])) for key in SUMMARY_KEYS}
    # “有风险”的口径 = 高风险 + 需评估 + 未知许可证，即所有非明确的 low。
    at_risk = len(classified) - counts["low"]
    return {
        "total": len(classified),
        "high": counts["high"],
        "medium": counts["medium"],
        "low": counts["low"],
        "unknown": counts["unknown"],
        "at_risk": at_risk,
        "manual_review": len(manual_review_deps(classified)),
        "incompatible": len(incompatible_deps(classified)),
    }


def render_markdown(project, classified):
    """渲染完整报告。"""
    groups = group_by_risk(classified)
    stats = summarize(classified)
    manual = manual_review_deps(classified)
    lines = [
        f"# {project} 依赖许可证审计",
        "",
        f"- 依赖总数：{stats['total']}",
        f"- 高风险：{stats['high']}",
        f"- 需评估：{stats['medium']}",
        f"- 未知许可证：{stats['unknown']}",
        f"- 有风险合计：{stats['at_risk']}",
        f"- 许可证不兼容：{stats['incompatible']}",
        f"- 需人工确认：{stats['manual_review']}",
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
                f"- {dep['name']} {dep['version']} — {dep['license'] or '清单未填'}（{scope}依赖）"
            )
        lines.append("")

    lines.append("## 需人工确认")
    if manual:
        for dep in sorted(manual, key=lambda d: d["name"]):
            lines.append(f"- {dep['name']} {dep['version']} — {dep['license'] or '清单未填'}")
    else:
        lines.append("- （无）")
    return "\n".join(lines) + "\n"


def report_payload(project, classified):
    """报告的结构化数据，CI 直接吃这份，不用解析 Markdown。"""
    stats = summarize(classified)
    deps = sorted(classified, key=lambda d: (SEVERITY.get(d["risk"], 99), d["name"]))
    return {
        "project": project,
        "summary": stats,
        "dependencies": [
            {
                "name": dep["name"],
                "version": dep["version"],
                "license": dep["license"],
                "direct": dep["direct"],
                "scope": "direct" if dep["direct"] else "transitive",
                "risk": dep["risk"],
                "manual_review": _manual_review(dep),
                "incompatible": _incompatible(dep),
            }
            for dep in deps
        ],
        # 许可证不兼容的那批单独列出来，CI 侧可以直接按名字筛。
        "incompatible": sorted(dep["name"] for dep in incompatible_deps(classified)),
        "manual_review": sorted(dep["name"] for dep in manual_review_deps(classified)),
    }


def render_json(project, classified, indent=2):
    """渲染 JSON 报告（字符串）。"""
    return json.dumps(
        report_payload(project, classified), ensure_ascii=False, indent=indent
    ) + "\n"