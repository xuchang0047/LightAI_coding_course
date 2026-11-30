"""把统计结果渲染成 Markdown 日报，以及企业微信机器人卡片。"""
import json


def _busiest_text(busiest):
    return f"最忙时段：{busiest} 点" if busiest else "最忙时段：（今日无告警）"


def render_digest(day, total, calls, latency, busiest, severities):
    """纯 Markdown 日报（本地看、贴文档用）。busiest 是两位数的小时字符串。"""
    lines = [
        f"# 值班日报 · {day}",
        "",
        f"- 告警总数：{total}",
        f"- {_busiest_text(busiest)}",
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


class WeComCard(dict):
    """企业微信机器人消息体（msgtype=markdown 的卡片）。

    本质就是个 dict，可以直接 json.dumps 后 POST 给 webhook；
    另外让 `"zhangwei" in card` 和 `str(card)` 落在正文上，方便直接断言/打印。
    """

    @property
    def content(self):
        return self["markdown"]["content"]

    def __contains__(self, item):
        return dict.__contains__(self, item) or (isinstance(item, str) and item in self.content)

    def __str__(self):
        return self.content


def render_card_content(day, total, calls, latency, busiest, severities, ack=None):
    """企业微信 markdown 卡片的正文。

    比 Markdown 日报多一列"响应时间"：每个被呼叫的人都会带上平均响应
    （触发 → 认领）和平均闭环（触发 → 关闭）分钟数，后者仍是可选的。
    """
    lines = [
        f"## 值班日报 · {day}",
        f"> 告警总数：<font color=\"info\">{total}</font>",
        f"> {_busiest_text(busiest)}",
        "",
        "**呼叫次数 / 响应时间**",
    ]
    if calls:
        for name, n in calls.most_common():
            parts = [f"{name} × **{n}**"]
            ack_minutes = (ack or {}).get(name)
            if ack_minutes is not None:
                parts.append(f"平均响应 {ack_minutes:.0f} 分钟")
            resolve_minutes = latency.get(name)
            if resolve_minutes is not None:
                parts.append(f"平均闭环 {resolve_minutes:.0f} 分钟")
            if ack_minutes is None and resolve_minutes is None:
                parts.append("暂无闭环记录")
            lines.append("- " + " · ".join(parts))
    else:
        lines.append("- （今日无告警）")

    lines += ["", "**严重级别**"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"- {level} × {n}")
    else:
        lines.append("- （今日无告警）")
    return "\n".join(lines) + "\n"


def render_card(day, total, calls, latency, busiest, severities, ack=None):
    """可以直接扔给企业微信机器人 webhook 的消息体。

    参数与 render_digest 一致（`ack` 是额外可选的平均响应时间），这样 CLI 两种
    输出格式可以共用同一份统计结果。
    """
    return WeComCard({
        "msgtype": "markdown",
        "markdown": {
            "content": render_card_content(
                day, total, calls, latency, busiest, severities, ack=ack
            )
        },
    })


def dumps_card(card):
    """序列化成 webhook body。ensure_ascii=False 让中文在日志里可读。"""
    return json.dumps(card, ensure_ascii=False)