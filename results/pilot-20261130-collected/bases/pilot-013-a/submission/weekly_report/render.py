"""把统计结果渲染成周报：Markdown（默认）或飞书卡片 JSON。"""
import json


def _topic_lines(topics, limit=5):
    if topics:
        return [f"- #{name} × {n}" for name, n in topics.most_common(limit)]
    return ["- （本周无标记话题）"]


def render(chat_name, total, top, topics):
    lines = [
        f"# {chat_name} 周报",
        "",
        f"- 消息总数：{total}",
        f"- 活跃贡献者：{', '.join(top) if top else '（无）'}",
        "",
        "## 热门话题",
    ]
    lines.extend(_topic_lines(topics))
    return "\n".join(lines) + "\n"


def build_card(chat_name, total, top, topics):
    """飞书「消息卡片」的结构体（可直接推送到群）。"""
    body = [
        f"**消息总数**：{total}",
        f"**活跃贡献者**：{', '.join(top) if top else '（无）'}",
        "",
        "**热门话题**",
        *_topic_lines(topics),
    ]
    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "template": "blue",
            "title": {"tag": "plain_text", "content": f"{chat_name} 周报"},
        },
        "elements": [
            {"tag": "div", "text": {"tag": "lark_md", "content": "\n".join(body)}}
        ],
    }


def render_card(chat_name, total, top, topics):
    """渲染成飞书卡片 JSON 文本。"""
    return json.dumps(build_card(chat_name, total, top, topics),
                      ensure_ascii=False, indent=2) + "\n"