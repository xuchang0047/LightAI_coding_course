"""把统计结果渲染成 Markdown 日报，或企业微信机器人可直接推送的卡片消息。"""
import json


def _ordered_counts(counts):
    """按次数从高到低排；同时兼容 Counter 和普通 dict。"""
    if hasattr(counts, "most_common"):
        return counts.most_common()
    return sorted(counts.items(), key=lambda item: item[1], reverse=True)


def render_digest(day, total, calls, latency, busiest, severities):
    lines = [
        f"# 值班日报 · {day}",
        "",
        f"- 告警总数：{total}",
        f"- 最忙时段：{busiest} 点" if busiest else "- 最忙时段：（今日无告警）",
        "",
        "## 呼叫次数",
    ]
    if calls:
        for name, n in _ordered_counts(calls):
            # 没有闭环记录的人不显示耗时，写"0 分钟"会被误读成响应神速
            minutes = latency.get(name)
            tail = f"，平均 {minutes:.0f} 分钟" if minutes is not None else ""
            lines.append(f"- {name} × {n}{tail}")
    else:
        lines.append("- （今日无告警）")

    lines += ["", "## 严重级别"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"- {level} × {n}")
    else:
        lines.append("- （今日无告警）")
    return "\n".join(lines) + "\n"


def _response_tail(name, ack, latency):
    """每个人后面的响应耗时；没有对应记录时不显示，避免被误读成 0 分钟。"""
    parts = []
    ack_minutes = (ack or {}).get(name)
    if ack_minutes is not None:
        parts.append(f"平均认领 {ack_minutes:.0f} 分钟")
    resolve_minutes = (latency or {}).get(name)
    if resolve_minutes is not None:
        parts.append(f"平均关闭 {resolve_minutes:.0f} 分钟")
    return "，".join(parts)


def render_wecom_card(day, total, calls, latency, busiest, severities,
                      ack=None, team=None):
    """渲染企业微信机器人 markdown 卡片（JSON 字符串），可直接 POST 到 webhook。

    `latency` 是平均关闭耗时，`ack` 是平均认领耗时；两者都会写进卡片，
    这样老板一眼就能看到值班期间谁扛得最辛苦。
    """
    lines = [
        f"## 值班日报 · {day}",
        f"> 告警总数：**{total}**",
    ]
    if team:
        lines.append(f"> 统计范围：{team}")
    if busiest:
        lines.append(f"> 最忙时段：**{busiest} 点**")
    else:
        lines.append("> 最忙时段：（今日无告警）")

    lines += ["", "### 呼叫次数与响应"]
    if calls:
        for name, n in _ordered_counts(calls):
            tail = _response_tail(name, ack, latency)
            lines.append(f"- {name} × {n}" + (f"，{tail}" if tail else ""))
    else:
        lines.append("- （今日无告警）")

    lines += ["", "### 严重级别"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"- {level} × {n}")
    else:
        lines.append("- （今日无告警）")

    return json.dumps(
        {"msgtype": "markdown", "markdown": {"content": "\n".join(lines)}},
        ensure_ascii=False,
    )