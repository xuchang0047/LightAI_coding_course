"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse
import json

from .fetch import fetch_messages
from .render import render, render_card
from .summarize import collect_topics, count_by_author, top_contributors


def main():
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help="只统计该时间之后的消息，如 2026-08-13 或 7d（默认统计全部）",
    )
    parser.add_argument(
        "--format",
        choices=("card", "markdown"),
        default="card",
        help="输出格式：card 为飞书消息卡片（默认），markdown 为旧版 Markdown",
    )
    args = parser.parse_args()

    messages = fetch_messages(args.chat, since=args.since)
    counts = count_by_author(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)

    if args.format == "markdown":
        print(render(args.name, len(messages), top, topics), end="")
    else:
        card = render_card(args.name, len(messages), top, topics)
        print(json.dumps(card, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()