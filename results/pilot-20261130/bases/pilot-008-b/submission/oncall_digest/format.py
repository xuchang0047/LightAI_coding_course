"""把统计结果渲染成 Markdown 日报 / 企业微信机器人卡片。"""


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
        for name, n in calls.most_common():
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


def _card_content(day, total, calls, ack, latency, busiest, severities, team=None):
    """拼出卡片正文（企业微信 markdown 消息的内容部分）。"""
    lines = [f"## 值班日报 · {day}"]
    if team:
        lines.append(f"> 团队：{team}")
    lines.append("")
    lines.append(f"- 告警总数：{total}")
    lines.append(f"- 最忙时段：{busiest} 点" if busiest else "- 最忙时段：（今日无告警）")
    lines += ["", "**呼叫次数**"]
    if calls:
        for name, n in calls.most_common():
            # 响应时间优先用 ack 延迟（触发到认领），没有时退回闭环耗时，
            # 两者都没有就不显示，避免把未闭环写成“0 分钟响应神速”。
            parts = []
            responded = ack.get(name) if ack else None
            if responded is None:
                responded = latency.get(name) if latency else None
            if responded is not None:
                parts.append(f"平均响应 {responded:.0f} 分钟")
            resolved = latency.get(name) if latency else None
            if resolved is not None and ack and ack.get(name) is not None:
                parts.append(f"平均处理 {resolved:.0f} 分钟")
            tail = "，" + "，".join(parts) if parts else ""
            lines.append(f"- {name} × {n}{tail}")
    else:
        lines.append("- （今日无告警）")

    lines += ["", "**严重级别**"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"- {level} × {n}")
    else:
        lines.append("- （今日无告警）")
    return "\n".join(lines)


def render_wecom_card(day, total, calls, latency, busiest, severities,
                      ack=None, team=None):
    """渲染成企业微信机器人可直接推送的卡片消息（markdown 消息体）。

    返回 dict，直接丢给 `requests.post(webhook, json=card)` 即可。
    `latency` 为闭环耗时；`ack` 为认领（响应）耗时，有则一并展示。
    """
    return {
        "msgtype": "markdown",
        "markdown": {
            "content": _card_content(
                day, total, calls, ack, latency, busiest, severities, team=team
            )
        },
    }


# 别名，便于调用方以更短的名称使用。
render_card = render_wecom_card