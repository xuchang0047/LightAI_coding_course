"""把统计结果渲染成日报：Markdown（人看）和企业微信机器人卡片（推群）。"""
import json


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


def card_content(day, total, calls, latency, busiest, severities, team=None):
    """企业微信 markdown 卡片里的正文。"""
    title = f"值班日报 · {day}"
    if team:
        title += f" · {team}"
    lines = [
        f"## {title}",
        f"> 告警总数：{total}",
        f"> 最忙时段：{busiest} 点" if busiest else "> 最忙时段：（今日无告警）",
        "",
        "### 呼叫次数与响应时间",
    ]
    if calls:
        for name, n in calls.most_common():
            minutes = latency.get(name)
            # 没有认领记录的人不写响应时间，避免写成"0 分钟"被误读
            tail = f"，平均响应 {minutes:.0f} 分钟" if minutes is not None else ""
            lines.append(f"> {name} × {n}{tail}")
    else:
        lines.append("> （今日无告警）")

    lines += ["", "### 严重级别"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"> {level} × {n}")
    else:
        lines.append("> （今日无告警）")
    return "\n".join(lines)


def render_wechat_card(day, total, calls, latency, busiest, severities, team=None):
    """渲染成企业微信机器人可直接 POST 的 markdown 卡片（JSON 字符串）。

    `latency` 是每个人的平均响应时间（触发到认领，单位分钟）。
    """
    return json.dumps(
        {
            "msgtype": "markdown",
            "markdown": {
                "content": card_content(
                    day, total, calls, latency, busiest, severities, team=team
                )
            },
        },
        ensure_ascii=False,
    )


# 别名，方便调用方按习惯取名
render_card = render_wechat_card
to_wechat_card = render_wechat_card