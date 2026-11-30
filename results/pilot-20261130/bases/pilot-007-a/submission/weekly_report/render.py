"""把统计结果渲染成 Markdown 周报或飞书卡片。"""
import json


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
    if topics:
        for name, n in topics.most_common(5):
            lines.append(f"- #{name} × {n}")
    else:
        lines.append("- （本周无标记话题）")
    return "\n".join(lines) + "\n"


def _topic_content(topics):
    if topics:
        return "\n".join(f"- #{name} × {n}" for name, n in topics.most_common(5))
    return "（本周无标记话题）"


def render_card(chat_name, total, top, topics):
    """渲染成飞书消息卡片（interactive card）的字典结构。

    可以直接作为 ``msg_type=interactive`` 的 content 推送到群里。
    """
    contributors = ", ".join(top) if top else "（无）"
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
                        "text": {"tag": "lark_md", "content": f"**活跃贡献者**\n{contributors}"},
                    },
                ],
            },
            {"tag": "hr"},
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": "**热门话题**\n" + _topic_content(topics),
                },
            },
        ],
    }


def render_card_json(chat_name, total, top, topics):
    """渲染成飞书卡片并序列化为 JSON 字符串。"""
    return json.dumps(
        render_card(chat_name, total, top, topics),
        ensure_ascii=False,
        indent=2,
    )