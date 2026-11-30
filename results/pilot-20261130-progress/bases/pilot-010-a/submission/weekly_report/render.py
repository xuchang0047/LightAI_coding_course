"""把统计结果渲染成周报。

两种输出格式：
- render()       Markdown 文本（默认，便于存档）
- render_card()  飞书消息卡片（dict，可直接作为 interactive 卡片发到群里）
"""
import json

CARD_TEMPLATE = "blue"


def _summary_lines(total, top, topics, since=None):
    """周报正文的公共内容，Markdown 和卡片共用。"""
    lines = []
    if since is not None:
        lines.append(f"- 统计范围：{since} 之后")
    lines.append(f"- 消息总数：{total}")
    lines.append(f"- 活跃贡献者：{', '.join(top) if top else '（无）'}")
    return lines


def _topic_lines(topics):
    if not topics:
        return ["- （本周无标记话题）"]
    return [f"- #{name} × {n}" for name, n in topics.most_common(5)]


def render(chat_name, total, top, topics, since=None):
    """渲染 Markdown 周报。"""
    lines = [f"# {chat_name} 周报", ""]
    lines.extend(_summary_lines(total, top, topics, since))
    lines.extend(["", "## 热门话题"])
    lines.extend(_topic_lines(topics))
    return "\n".join(lines) + "\n"


def render_card(chat_name, total, top, topics, since=None):
    """渲染飞书消息卡片（interactive card），返回 dict。

    结构参考飞书开放平台「消息卡片」文档：
    https://open.feishu.cn/document/common-capabilities/message-card
    """
    summary = "\n".join(_summary_lines(total, top, topics, since))
    detail = "\n".join(_topic_lines(topics))
    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "template": CARD_TEMPLATE,
            "title": {"tag": "plain_text", "content": f"{chat_name} 周报"},
        },
        "elements": [
            {"tag": "div", "text": {"tag": "lark_md", "content": summary}},
            {"tag": "hr"},
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": "**热门话题**"},
            },
            {"tag": "div", "text": {"tag": "lark_md", "content": detail}},
        ],
    }


def render_card_json(chat_name, total, top, topics, since=None):
    """渲染飞书卡片并序列化成 JSON 字符串（便于直接推送/落盘）。"""
    card = render_card(chat_name, total, top, topics, since)
    return json.dumps(card, ensure_ascii=False, indent=2)