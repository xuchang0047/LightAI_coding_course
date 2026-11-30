"""把统计结果渲染成 Markdown 周报，或飞书卡片。"""


def _topic_lines(topics, limit=5):
    """返回话题列表的文本行，如 ``#发布 × 3``。"""
    if topics:
        return [f"#{name} × {n}" for name, n in topics.most_common(limit)]
    return []


def render(chat_name, total, top, topics):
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


def render_card(chat_name, total, top, topics):
    """渲染成飞书交互卡片（dict，可直接 json 后推送到群里）。"""
    topic_lines = _topic_lines(topics)
    topics_md = "\n".join(f"- {line}" for line in topic_lines) if topic_lines else "（本周无标记话题）"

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
                            "content": "**活跃贡献者**\n"
                            + (", ".join(top) if top else "（无）"),
                        },
                    },
                ],
            },
            {"tag": "hr"},
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**热门话题**\n{topics_md}"},
            },
        ],
    }