"""把统计结果渲染成周报：Markdown 或飞书卡片。"""
import json


def _topic_items(topics, limit=5):
    if not topics:
        return []
    return [(name, n) for name, n in topics.most_common(limit)]


def render(chat_name, total, top, topics):
    """渲染成 Markdown 周报。"""
    lines = [
        f"# {chat_name} 周报",
        "",
        f"- 消息总数：{total}",
        f"- 活跃贡献者：{', '.join(top) if top else '（无）'}",
        "",
        "## 热门话题",
    ]
    items = _topic_items(topics)
    if items:
        for name, n in items:
            lines.append(f"- #{name} × {n}")
    else:
        lines.append("- （本周无标记话题）")
    return "\n".join(lines) + "\n"


def build_card(chat_name, total, top, topics):
    """构造飞书交互卡片（interactive card）的 JSON 结构。

    返回可直接 POST 到飞书 webhook / 消息接口的 dict。
    """
    summary = "\n".join([
        f"- 消息总数：**{total}**",
        f"- 活跃贡献者：{', '.join(top) if top else '（无）'}",
    ])

    items = _topic_items(topics)
    if items:
        topic_text = "\n".join(f"- #{name} × {n}" for name, n in items)
    else:
        topic_text = "- （本周无标记话题）"

    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "template": "blue",
                "title": {"tag": "plain_text", "content": f"{chat_name} 周报"},
            },
            "elements": [
                {"tag": "div", "text": {"tag": "lark_md", "content": summary}},
                {"tag": "hr"},
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**热门话题**\n{topic_text}",
                    },
                },
            ],
        },
    }


def render_card(chat_name, total, top, topics):
    """同 :func:`build_card`，保留旧命名习惯的别名。"""
    return build_card(chat_name, total, top, topics)


def render_card_json(chat_name, total, top, topics, **kwargs):
    """飞书卡片 JSON 字符串（缩进过的，方便直接贴到群里/日志里）。"""
    return json.dumps(
        build_card(chat_name, total, top, topics), ensure_ascii=False, **kwargs
    )


def render_json(chat_name, total, top, topics, **kwargs):
    """``render_card_json`` 的别名，方便 ``--format json`` 之类的用法。"""
    return render_card_json(chat_name, total, top, topics, **kwargs)