"""把统计结果渲染成 Markdown 周报，或飞书消息卡片。"""
import json

TOP_TOPICS = 5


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
        for name, n in topics.most_common(TOP_TOPICS):
            lines.append(f"- #{name} × {n}")
    else:
        lines.append("- （本周无标记话题）")
    return "\n".join(lines) + "\n"


def render_card(chat_name, total, top, topics, title_suffix="周报", template="blue"):
    """渲染成飞书「消息卡片」JSON（可直接丢给 im/v1/messages 发送）。

    结构参考开放平台的卡片 v1 协议：config / header / elements。
    """
    contributors = "、".join(top) if top else "（无）"
    if topics:
        topic_lines = [f"{i}. #{name} × {n}" for i, (name, n) in
                       enumerate(topics.most_common(TOP_TOPICS), start=1)]
    else:
        topic_lines = ["（本周无标记话题）"]

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "template": template,
            "title": {"tag": "plain_text", "content": f"{chat_name} {title_suffix}".strip()},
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
                    "content": "**热门话题**\n" + "\n".join(topic_lines),
                },
            },
        ],
    }


def render_card_json(chat_name, total, top, topics, **kwargs):
    """飞书卡片 JSON 字符串，方便直接打印/推送。"""
    return json.dumps(render_card(chat_name, total, top, topics, **kwargs),
                      ensure_ascii=False, indent=2)