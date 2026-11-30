"""把分级结果渲染成 Markdown / JSON 报告。"""
import json

from .classify import UNKNOWN, is_incompatible

# 渲染顺序按危险程度从高到低；SEVERITY 里没有的等级排在最后，避免直接 KeyError。
# unknown 排在 high 之后：它不是"没风险"，而是"看不出来"，同样需要优先处理。
SEVERITY = {"high": 0, "unknown": 1, "medium": 2, "low": 3}
LABEL = {
    "high": "高风险",
    "unknown": "未知许可证",
    "medium": "需评估",
    "low": "低风险",
}

# 有风险 = 不是明确低风险的那些（high / medium / unknown）。
RISKY_LEVELS = ("high", "medium", UNKNOWN)


def group_by_risk(classified):
    """等级 → 该等级下的依赖列表。"""
    groups = {}
    for dep in classified:
        groups.setdefault(dep["risk"], []).append(dep)
    return groups


def _ordered_levels(groups):
    return sorted(groups, key=lambda level: (SEVERITY.get(level, 99), level))


def summarize(classified):
    """统计台账要用的数字。所有口径都放在这里，Markdown 和 JSON 共用。"""
    groups = group_by_risk(classified)
    manual = [dep for dep in classified if dep["manual_review"]]
    incompatible = [
        dep
        for dep in classified
        if dep.get("incompatible", is_incompatible(dep.get("license")))
    ]
    counts = {
        "total": len(classified),
        "high": len(groups.get("high", [])),
        "medium": len(groups.get("medium", [])),
        "low": len(groups.get("low", [])),
        "unknown": len(groups.get(UNKNOWN, [])),
        "manual_review": len(manual),
        "incompatible": len(incompatible),
    }
    counts["risky"] = sum(counts[level] for level in RISKY_LEVELS)
    return counts


def render_markdown(project, classified):
    """渲染完整报告。"""
    groups = group_by_risk(classified)
    manual = [dep for dep in classified if dep["manual_review"]]
    counts = summarize(classified)
    lines = [
        f"# {project} 依赖许可证审计",
        "",
        f"- 依赖总数：{counts['total']}",
        f"- 高风险：{counts['high']}",
        f"- 需评估：{counts['medium']}",
        f"- 未知许可证：{counts['unknown']}",
        f"- 有风险（非低风险）：{counts['risky']}",
        f"- 许可证不兼容：{counts['incompatible']}",
        f"- 需人工确认：{counts['manual_review']}",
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


def _sort_key(dep):
    return (SEVERITY.get(dep.get("risk"), 99), dep.get("name", ""))


def build_report(project, classified):
    """构造结构化报告，供 JSON 输出和 CI 统计使用。"""
    counts = summarize(classified)
    ordered = sorted(classified, key=_sort_key)
    incompatible = [
        dep
        for dep in ordered
        if dep.get("incompatible", is_incompatible(dep.get("license")))
    ]
    manual = [dep for dep in ordered if dep.get("manual_review")]
    return {
        "project": project,
        "summary": counts,
        # 兼容按顶层字段取计数的用法，和 summary 内容一致。
        "counts": dict(counts),
        "total": counts["total"],
        "risky": counts["risky"],
        "by_risk": {
            "high": counts["high"],
            "medium": counts["medium"],
            "low": counts["low"],
            UNKNOWN: counts["unknown"],
        },
        "dependencies": [dict(dep) for dep in ordered],
        # CI 要能直接筛出许可证不兼容的依赖，不用再解析 Markdown。
        "incompatible": [dict(dep) for dep in incompatible],
        "needs_manual_review": [dict(dep) for dep in manual],
    }


# 常见别名，方便调用方按自己的习惯取名。
to_dict = build_report


def render_json(project, classified, indent=2):
    """渲染 JSON 报告（字符串）。"""
    return json.dumps(build_report(project, classified), ensure_ascii=False, indent=indent) + "\n"