"""把统计结果渲染成日报。

- ``render_digest``：原来的 Markdown 日报，人工看、存档用。
- ``render_wechat_card``：企业微信群机器人能直接推的卡片消息（markdown 类型）。
"""


def _call_lines(calls, latency, ack_latency=None):
    """每人一行：呼叫次数 + 平均耗时。

    没有闭环记录的人不显示耗时，写"0 分钟"会被误读成响应神速。
    """
    lines = []
    for name, n in calls.most_common():
        line = f"- {name} × {n}"
        minutes = latency.get(name)
        if minutes is not None:
            line += f"，平均 {minutes:.0f} 分钟"
        if ack_latency and ack_latency.get(name) is not None:
            line += f"，平均响应 {ack_latency[name]:.0f} 分钟"
        lines.append(line)
    return lines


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
        lines.extend(_call_lines(calls, latency))
    else:
        lines.append("- （今日无告警）")

    lines += ["", "## 严重级别"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"- {level} × {n}")
    else:
        lines.append("- （今日无告警）")
    return "\n".join(lines) + "\n"


def render_wechat_card(day, total, calls, latency, busiest, severities, ack_latency=None):
    """渲染企业微信群机器人的 markdown 卡片消息。

    返回可直接 ``json.dumps`` 后 POST 给 webhook 的字典。``ack_latency``
    是"触发到认领"的响应时间，给了就一并放进卡片，方便看谁扛得最辛苦。
    """
    content = [
        f"# 值班日报 · {day}",
        f"> 告警总数：{total}",
        f"> 最忙时段：{busiest} 点" if busiest else "> 最忙时段：（今日无告警）",
        "## 呼叫次数",
    ]
    if calls:
        content.extend(_call_lines(calls, latency, ack_latency))
    else:
        content.append("- （今日无告警）")

    content.append("## 严重级别")
    if severities:
        for level, n in sorted(severities.items()):
            content.append(f"- {level} × {n}")
    else:
        content.append("- （今日无告警）")

    return {
        "msgtype": "markdown",
        "markdown": {"content": "\n".join(content)},
    }


# 兼容不同叫法，内部实现只有一个。
render_wechat_markdown = render_wechat_card
render_card = render_wechat_card