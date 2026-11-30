"""把统计结果渲染成日报。

两种输出：

- `render_digest`：Markdown 日报（终端里看、贴文档用）；
- `render_wecom_card`：企业微信群机器人消息体，`requests.post(webhook, json=...)` 就能直接推群。
"""


def _minutes(value):
    """耗时统一按整数分钟展示，小数四舍五入。"""
    return f"{value:.0f} 分钟"


def _person_line(name, n, ack, resolve):
    """一个人一行：呼叫次数 + 平均响应耗时 + 平均处理耗时。

    没有闭环记录的人不显示对应的耗时，写"0 分钟"会被误读成响应神速。
    """
    parts = [f"{n} 次"]
    if ack is not None:
        parts.append(f"平均响应 {_minutes(ack)}")
    if resolve is not None:
        parts.append(f"平均处理 {_minutes(resolve)}")
    return f"> {name}：" + " · ".join(parts)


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


def render_wecom_card(day, total, calls, ack, resolve, busiest, severities):
    """企业微信群机器人消息体（msgtype=markdown，群聊里显示成一张卡片）。

    返回可直接 `json.dumps` 后 POST 到 webhook 的 dict。

    企业微信的 markdown 只支持有限的语法：标题、加粗、引用（`>`，卡片里显示成
    灰色引用块）、`<font color="info|comment|warning">`，不支持表格。
    """
    lines = [f"## 值班日报 · {day}"]

    if total:
        lines.append(f'> 告警总数：<font color="warning">{total}</font>')
        lines.append(f"> 最忙时段：{busiest} 点" if busiest else "> 最忙时段：—")
        if severities:
            breakdown = "，".join(
                f"{level} × {n}" for level, n in sorted(severities.items())
            )
            lines.append(f"> 严重级别：{breakdown}")
    else:
        lines.append("> 今日无告警，值班同学可以早点睡")

    lines += ["", "**呼叫次数与响应耗时**"]
    if calls:
        for name, n in calls.most_common():
            lines.append(_person_line(name, n, ack.get(name), resolve.get(name)))
    else:
        lines.append("> （今日无告警）")

    content = "\n".join(lines)
    return {"msgtype": "markdown", "markdown": {"content": content}}