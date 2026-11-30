"""把统计结果渲染成 Markdown 周报或飞书卡片。"""
import json

TOPIC_LIMIT = 5


def _contributors_text(top):
    return ", ".join(top) if top else "（无）"


def _topic_lines(topics):
    """返回 ``(#话题, 次数)`` 列表；无话题时返回空列表。"""
    if not topics:
        return []
    return [(f"#{name}", n) for name, n in topics.most_common(TOPIC_LIMIT)]


def render(chat_name, total, top, topics):
    """渲染 Markdown 周报（默认输出格式）。"""
    lines = [
        f"# {chat_name} 周报",
        "",
        f"- 消息总数：{total}",
        f"- 活跃贡献者：{_contributors_text(top)}",
        "",
        "## 热门话题",
    ]
    topic_lines = _topic_lines(topics)
    if topic_lines:
        for name, n in topic_lines:
            lines.append(f"- {name} × {n}")
    else:
        lines.append("- （本周无标记话题）")
    return "\n".join(lines) + "\n"


def render_card(chat_name, total, top, topics):
    """渲染飞书消息卡片（interactive card 的 ``card`` 字段）。"""
    topic_lines = _topic_lines(topics)
    if topic_lines:
        topics_md = "**热门话题**\n" + "\n".join(f"- {name} × {n}" for name, n in topic_lines)
    else:
        topics_md = "**热门话题**\n（本周无标记话题）"

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "template": "blue",
            "title": {"tag": "plain_text", "content": f"{chat_name} 周报"},
        },
        "elements": [
            {
                "tag": "div",
                "fields": [
                    {
                        "is_short": True,
                        "text": {"tag": "lark_md", "content": f"**消息总数**\n{total}"},
                    },
                    {
                        "is_short": True,
                        "text": {
                            "tag": "lark_md",
                            "content": f"**活跃贡献者**\n{_contributors_text(top)}",
                        },
                    },
                ],
            },
            {"tag": "hr"},
            {"tag": "div", "text": {"tag": "lark_md", "content": topics_md}},
        ],
    }


def render_card_message(chat_name, total, top, topics):
    """渲染成可直接 POST 给飞书群机器人的消息体。"""
    return {
        "msg_type": "interactive",
        "card": render_card(chat_name, total, top, topics),
    }


def render_card_json(chat_name, total, top, topics, indent=2):
    """渲染成可直接推送的 JSON 字符串（不转义中文）。"""
    return json.dumps(
        render_card_message(chat_name, total, top, topics),
        ensure_ascii=False,
        indent=indent,
    )