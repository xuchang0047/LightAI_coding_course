"""把统计结果渲染成 Markdown 日报 / 企业微信机器人卡片。"""
import json


def _busiest_line(busiest):
    return f"最忙时段：{busiest} 点" if busiest else "最忙时段：（今日无告警）"


def _latency_tail(minutes):
    # 没有闭环记录的人不显示耗时，写"0 分钟"会被误读成响应神速
    return f"，平均 {minutes:.0f} 分钟" if minutes is not None else ""


def render_digest(day, total, calls, latency, busiest, severities):
    lines = [
        f"# 值班日报 · {day}",
        "",
        f"- 告警总数：{total}",
        f"- {_busiest_line(busiest)}",
        "",
        "## 呼叫次数",
    ]
    if calls:
        for name, n in calls.most_common():
            lines.append(f"- {name} × {n}{_latency_tail(latency.get(name))}")
    else:
        lines.append("- （今日无告警）")

    lines += ["", "## 严重级别"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"- {level} × {n}")
    else:
        lines.append("- （今日无告警）")
    return "\n".join(lines) + "\n"


def _severity_line(severities):
    if not severities:
        return "严重级别：（今日无告警）"
    parts = " · ".join(f"{level} × {n}" for level, n in sorted(severities.items()))
    return f"严重级别：{parts}"


def wecom_card_payload(day, total, calls, latency, busiest, severities,
                       ack=None):
    """企业微信（群机器人）markdown 卡片，返回可直接 POST 的 dict。

    `latency` 是按人的平均处理时长（触发到关闭），`ack` 是按人的平均响应时长
    （触发到认领），两者都会写进卡片——老板想知道谁扛得最辛苦。
    """
    ack = ack or {}
    lines = [
        f"# 值班日报 · {day}",
        f"> 告警总数：<font color=\"info\">{total}</font>",
        f"> {_busiest_line(busiest)}",
        f"> {_severity_line(severities)}",
        "",
        "**呼叫次数 / 响应时长**",
    ]
    if calls:
        for name, n in calls.most_common():
            tail = ""
            if ack.get(name) is not None:
                tail += f"，平均响应 {ack[name]:.0f} 分钟"
            if latency.get(name) is not None:
                tail += f"，平均处理 {latency[name]:.0f} 分钟"
            lines.append(f"- {name} × {n}{tail}")
    else:
        lines.append("- （今日无告警）")
    return {
        "msgtype": "markdown",
        "markdown": {"content": "\n".join(lines)},
    }


def render_wecom_card(day, total, calls, latency, busiest, severities,
                      ack=None):
    """企业微信机器人卡片的 JSON 文本，可以直接丢给 `curl -d`。"""
    return json.dumps(
        wecom_card_payload(day, total, calls, latency, busiest, severities, ack),
        ensure_ascii=False,
    )