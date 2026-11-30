"""把分级结果渲染成 Markdown 报告，或导出成给 CI 统计用的 JSON。"""
import json

# 报告里的展示顺序：最需要人看的排前面。
# 未知许可证和 high 一样要顶到前面，不能沉到底部（Issue #23）。
DISPLAY_ORDER = {"unknown": 0, "high": 1, "medium": 2, "low": 3}
LABEL = {
    "unknown": "未知许可证（需确认）",
    "high": "高风险",
    "medium": "需评估",
    "low": "低风险",
}


def group_by_risk(classified):
    """等级 → 该等级下的依赖列表。"""
    groups = {}
    for dep in classified:
        groups.setdefault(dep["risk"], []).append(dep)
    return groups


def _ordered_levels(groups):
    return sorted(groups, key=lambda level: (DISPLAY_ORDER.get(level, 99), level))


def _display_license(dep):
    return dep["license"] or "清单未填"


def summarize(classified):
    """统计口径集中在这里，Markdown 和 JSON 共用，免得两边对不上。"""
    groups = group_by_risk(classified)
    return {
        "total": len(classified),
        "low": len(groups.get("low", [])),
        "medium": len(groups.get("medium", [])),
        "high": len(groups.get("high", [])),
        "unknown": len(groups.get("unknown", [])),
        "manual_review": sum(1 for dep in classified if dep["manual_review"]),
        "incompatible": sum(1 for dep in classified if dep.get("incompatible")),
        # 台账要的那个数：除低风险以外都算有风险，未知许可证也算在内。
        "risky": sum(1 for dep in classified if dep["risk"] != "low"),
    }


def render_markdown(project, classified):
    """渲染完整报告。"""
    groups = group_by_risk(classified)
    manual = [dep for dep in classified if dep["manual_review"]]
    summary = summarize(classified)
    lines = [
        f"# {project} 依赖许可证审计",
        "",
        f"- 依赖总数：{summary['total']}",
        f"- 有风险的依赖：{summary['risky']}",
        f"- 高风险：{summary['high']}",
        f"- 需评估：{summary['medium']}",
        f"- 未知许可证：{summary['unknown']}",
        f"- 许可证不兼容：{summary['incompatible']}",
        f"- 需人工确认：{summary['manual_review']}",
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
                f"- {dep['name']} {dep['version']} — {_display_license(dep)}（{scope}依赖）"
            )
        lines.append("")

    lines.append("## 需人工确认")
    if manual:
        for dep in sorted(manual, key=lambda d: d["name"]):
            lines.append(f"- {dep['name']} {dep['version']} — {_display_license(dep)}")
    else:
        lines.append("- （无）")
    return "\n".join(lines) + "\n"


def build_json_report(project, classified):
    """组装 JSON 报告的内容（dict），字段稳定，方便 CI 直接筛。"""
    summary = summarize(classified)
    deps = sorted(classified, key=lambda d: d["name"])
    return {
        "project": project,
        "summary": summary,
        "dependencies": [
            {
                "name": dep["name"],
                "version": dep["version"],
                "license": dep["license"],
                "direct": dep["direct"],
                "risk": dep["risk"],
                "manual_review": dep["manual_review"],
                "compatibility": dep.get("compatibility", "unknown"),
                "incompatible": bool(dep.get("incompatible")),
            }
            for dep in deps
        ],
        # 便捷字段：CI 想“直接把不兼容的筛出来”时不用遍历 dependencies。
        "incompatible_dependencies": [dep["name"] for dep in deps if dep.get("incompatible")],
    }


def render_json(project, classified):
    """渲染 JSON 报告（字符串）。"""
    return json.dumps(build_json_report(project, classified), ensure_ascii=False, indent=2) + "\n"