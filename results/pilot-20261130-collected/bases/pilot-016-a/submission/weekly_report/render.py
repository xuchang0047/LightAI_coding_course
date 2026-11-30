"""把统计结果渲染成周报：Markdown 或飞书卡片。"""
import json


def _topic_lines(topics, limit=5):
    if topics:
        return [f"- #{name} × {n}" for name, n in topics.most_common(limit)]
    return ["- （本周无标记话题）"]


def render(chat_name, total, top, topics, since=None):
    """渲染成 Markdown 周报。"""
    lines = [
        f"# {chat_name} 周报",
        "",
        f"- 消息总数：{total}",
        f"- 活跃贡献者：{', '.join(top) if top else '（无）'}",
    ]
    if since:
        lines.append(f"- 统计区间：{since} 之后")
    lines += ["", "## 热门话题"]
    lines.extend(_topic_lines(topics))
    return "\n".join(lines) + "\n"


def build_card(chat_name, total, top, topics, since=None):
    """构造飞书 interactive 卡片（dict），可直接作为消息体推送。"""
    summary = [
        f"- 消息总数：{total}",
        f"- 活跃贡献者：{', '.join(top) if top else '（无）'}",
    ]
    if since:
        summary.append(f"- 统计区间：{since} 之后")

    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "template": "blue",
                "title": {"tag": "plain_text", "content": f"{chat_name} 周报"},
            },
            "elements": [
                {"tag": "div", "text": {"tag": "lark_md", "content": "\n".join(summary)}},
                {"tag": "hr"},
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": "**热门话题**\n" + "\n".join(_topic_lines(topics)),
                    },
                },
            ],
        },
    }


def render_card(chat_name, total, top, topics, since=None):
    """渲染成飞书卡片 JSON 字符串（UTF-8，不转义中文）。"""
    return json.dumps(
        build_card(chat_name, total, top, topics, since),
        ensure_ascii=False,
        indent=2,
    )