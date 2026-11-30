"""把统计结果渲染成周报：Markdown 或飞书消息卡片。"""
import json

# 卡片里最多展示多少个话题，和 Markdown 版保持一致。
MAX_TOPICS = 5


def render(chat_name, total, top, topics):
    """渲染 Markdown 版周报。"""
    lines = [
        f"# {chat_name} 周报",
        "",
        f"- 消息总数：{total}",
        f"- 活跃贡献者：{', '.join(top) if top else '（无）'}",
        "",
        "## 热门话题",
    ]
    if topics:
        for name, n in topics.most_common(MAX_TOPICS):
            lines.append(f"- #{name} × {n}")
    else:
        lines.append("- （本周无标记话题）")
    return "\n".join(lines) + "\n"


def _topic_lines(topics):
    if not topics:
        return ["（本周无标记话题）"]
    return [f"- #{name} × {n}" for name, n in topics.most_common(MAX_TOPICS)]


def render_card(chat_name, total, top, topics):
    """渲染飞书交互式卡片（可直接丢给 im/v1/messages 的 msg_type=interactive）。"""
    contributors = "、".join(top) if top else "（无）"
    card = {
        "config": {"wide_screen_mode": True, "enable_forward": True},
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
                    "content": "**热门话题**\n" + "\n".join(_topic_lines(topics)),
                },
            },
            {
                "tag": "note",
                "elements": [
                    {"tag": "plain_text", "content": "由 weekly-report 自动生成，数据来自飞书群消息"}
                ],
            },
        ],
    }
    return card


def render_card_json(chat_name, total, top, topics):
    """渲染成飞书卡片 JSON 文本，方便直接推到群里 / 存成文件。"""
    return json.dumps(
        render_card(chat_name, total, top, topics), ensure_ascii=False, indent=2
    )