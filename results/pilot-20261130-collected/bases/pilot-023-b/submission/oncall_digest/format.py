"""把统计结果渲染成 Markdown 日报 / 企业微信群机器人消息。

两个出口：

- `render_digest`：给人看的 Markdown。
- `build_wechat_payload` / `render_wechat_card` / `build_wechat_markdown`：
  企业微信群机器人可以直接 POST 的消息体（JSON 字符串）。

Issue #12 要求卡片里带上每个人的响应时间，所以这两个出口都同时吃
`latency`（触发 → 关闭）和 `ack`（触发 → 认领）两份人均耗时。
"""
import json

QUIET = "（今日无告警）"


def _title(day, team=None):
    return f"值班日报 · {day} · {team}" if team else f"值班日报 · {day}"


def _person_tail(name, ack, latency):
    """单个人的耗时描述。没有闭环记录时留空，写“0 分钟”会被误读成响应神速。"""
    if ack is not None and latency is not None:
        return f"，平均响应 {ack:.0f} 分钟，平均关闭 {latency:.0f} 分钟"
    if latency is not None:
        return f"，平均 {latency:.0f} 分钟"
    if ack is not None:
        return f"，平均响应 {ack:.0f} 分钟"
    return ""


def _person_line(name, n, ack, latency, card=False):
    """单个值班同学的"呼叫 + 响应时间"描述。

    card=True 时用卡片里的写法（`zhangwei：3 次 · 平均响应 6 分钟`），
    否则用 Markdown 日报的写法（`zhangwei × 3，平均响应 6 分钟`）。
    """
    if not card:
        return f"{name} × {n}{_person_tail(name, ack, latency)}"
    return f"{name}：" + _card_stats(n, ack, latency)


def _card_stats(n, ack, latency):
    """卡片里的"次数 + 两份耗时"。没有的记录不写，避免被当成 0 分钟。"""
    parts = [f"{n} 次"]
    if ack is not None:
        parts.append(f"平均响应 {ack:.0f} 分钟")
    if latency is not None:
        parts.append(f"平均关闭 {latency:.0f} 分钟")
    return " · ".join(parts)


# --------------------------------------------------------------------------- #
# Markdown
# --------------------------------------------------------------------------- #
def render_digest(day, total, calls, latency, busiest, severities,
                  team=None, ack=None):
    """渲染 Markdown 日报。

    `latency` / `ack` 是按人的平均耗时（分钟），可以是空 dict。
    """
    lines = [
        f"# {_title(day, team)}",
        "",
        f"- 告警总数：{total}",
        f"- 最忙时段：{busiest} 点" if busiest else f"- 最忙时段：{QUIET}",
        "",
        "## 呼叫次数",
    ]
    ack = ack or {}
    latency = latency or {}
    if calls:
        for name, n in calls.most_common():
            lines.append("- " + _person_line(name, n, ack.get(name), latency.get(name)))
    else:
        lines.append(f"- {QUIET}")

    lines += ["", "## 严重级别"]
    if severities:
        for level, n in sorted(severities.items()):
            lines.append(f"- {level} × {n}")
    else:
        lines.append(f"- {QUIET}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# 企业微信群机器人
# --------------------------------------------------------------------------- #
def build_wechat_markdown(day, total, calls, latency, busiest, severities,
                          team=None, ack=None):
    """群机器人 `msgtype=markdown` 的 content 文本。"""
    ack = ack or {}
    latency = latency or {}
    lines = [
        f'<font color="warning">{_title(day, team)}</font>',
        f'> 告警总数：<font color="comment">{total}</font>',
        f'> 最忙时段：<font color="comment">{busiest} 点</font>' if busiest
        else f'> 最忙时段：<font color="comment">{QUIET}</font>',
        "**呼叫次数与响应时间**",
    ]
    if calls:
        for name, n in calls.most_common():
            lines.append("> " + _person_line(name, n, ack.get(name), latency.get(name), card=True))
    else:
        lines.append(f"> {QUIET}")

    lines.append("**严重级别**")
    if severities:
        lines.append("> " + " · ".join(f"{lvl}：{n}" for lvl, n in sorted(severities.items())))
    else:
        lines.append(f"> {QUIET}")
    return "\n".join(lines)


def build_wechat_card(day, total, calls, latency, busiest, severities,
                      team=None, ack=None):
    """群机器人 `msgtype=template_card`（文本通知型卡片）的消息体。"""
    ack = ack or {}
    latency = latency or {}
    rows = []
    if calls:
        for name, n in calls.most_common():
            rows.append({
                "keyname": name,
                "value": _card_stats(n, ack.get(name), latency.get(name)),
            })
    else:
        rows.append({"keyname": "呼叫次数", "value": QUIET})

    if severities:
        rows.append({
            "keyname": "严重级别",
            "value": " · ".join(f"{lvl}：{n}" for lvl, n in sorted(severities.items())),
        })
    else:
        rows.append({"keyname": "严重级别", "value": QUIET})

    card = {
        "card_type": "text_notice",
        "source": {"desc": "oncall-digest", "desc_color": 1},
        "main_title": {
            "title": _title(day, team),
            "desc": f"告警总数 {total}",
        },
        "emphasis_content": {
            "title": f"{busiest} 点" if busiest else "无",
            "desc": "最忙时段",
        },
        "sub_title_text": f"值班期间共 {total} 条告警",
        "horizontal_content_list": rows,
    }
    return {"msgtype": "template_card", "template_card": card}


def build_wechat_payload(day, total, calls, latency, busiest, severities,
                         team=None, ack=None, msgtype="template_card"):
    """返回可直接 `POST` 给群机器人 webhook 的 dict。

    msgtype="template_card"：卡片；msgtype="markdown"：Markdown 消息。
    """
    if msgtype == "markdown":
        return {
            "msgtype": "markdown",
            "markdown": {
                "content": build_wechat_markdown(
                    day, total, calls, latency, busiest, severities, team=team, ack=ack
                )
            },
        }
    if msgtype == "template_card":
        return build_wechat_card(
            day, total, calls, latency, busiest, severities, team=team, ack=ack
        )
    raise ValueError(f"不支持的 msgtype：{msgtype}（可选 template_card / markdown）")


def render_wechat_card(day, total, calls, latency, busiest, severities,
                       team=None, ack=None, msgtype="template_card"):
    """把群机器人消息体序列化成 JSON 字符串，方便直接取值或写文件。"""
    payload = build_wechat_payload(
        day, total, calls, latency, busiest, severities,
        team=team, ack=ack, msgtype=msgtype,
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)