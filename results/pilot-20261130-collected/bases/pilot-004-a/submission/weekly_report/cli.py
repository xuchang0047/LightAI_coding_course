"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse
import json

from .fetch import fetch_messages
from .render import render, render_card
from .summarize import (collect_topics, count_by_author, filter_since,
                        top_contributors)


def main():
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help="只统计该时间之后的消息，如 2026-08-12、2026-08-12T09:00:00，"
        "或相对最近一条消息的 7d / 12h / 1w",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "card"),
        default="markdown",
        help="输出格式：markdown（默认）或 card（飞书卡片 JSON）",
    )
    args = parser.parse_args()

    messages = fetch_messages(args.chat)
    try:
        messages = filter_since(messages, args.since)
    except ValueError as exc:
        parser.error(str(exc))

    counts = count_by_author(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)

    if args.format == "card":
        print(json.dumps(render_card(args.name, len(messages), top, topics),
                         ensure_ascii=False, indent=2))
    else:
        print(render(args.name, len(messages), top, topics))


if __name__ == "__main__":
    main()