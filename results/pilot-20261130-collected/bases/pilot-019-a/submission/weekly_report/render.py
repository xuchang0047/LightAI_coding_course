"""把统计结果渲染成周报：Markdown，或可直接推送到飞书群的消息卡片。"""


def _contributors_text(top):
    return ", ".join(top) if top else "（无）"


def _topic_lines(topics):
    if topics:
        return [f"- #{name} × {n}" for name, n in topics.most_common(5)]
    return ["- （本周无标记话题）"]


def render(chat_name, total, top, topics):
    lines = [
        f"# {chat_name} 周报",
        "",
        f"- 消息总数：{total}",
        f"- 活跃贡献者：{_contributors_text(top)}",
        "",
        "## 热门话题",
        *_topic_lines(topics),
    ]
    return "\n".join(lines) + "\n"


def render_card(chat_name, total, top, topics):
    """渲染成飞书交互式卡片（dict），直接作为消息内容推送到群里。"""
    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "template": "blue",
            "title": {"tag": "plain_text", "content": f"{chat_name} 周报"},
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": (
                        f"消息总数：{total}\n"
                        f"活跃贡献者：{_contributors_text(top)}"
                    ),
                },
            },
            {"tag": "hr"},
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": "## 热门话题\n" + "\n".join(_topic_lines(topics)),
                },
            },
            {
                "tag": "note",
                "elements": [
                    {"tag": "plain_text", "content": "weekly-report 自动生成"}
                ],
            },
        ],
    }