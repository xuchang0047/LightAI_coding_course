"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse

from .fetch import fetch_messages
from .render import render, render_card_json
from .summarize import collect_topics, count_by_author, top_contributors


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help="只统计该时间点之后的消息，支持 ISO 日期（2026-08-13）或 7d / 1w 写法",
    )
    parser.add_argument(
        "--format",
        choices=["card", "markdown"],
        default="card",
        help="输出格式：card（飞书卡片，默认）或 markdown",
    )
    args = parser.parse_args(argv)

    messages = fetch_messages(args.chat, since=args.since)
    counts = count_by_author(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)

    if args.format == "markdown":
        print(render(args.name, len(messages), top, topics), end="")
    else:
        print(render_card_json(args.name, len(messages), top, topics))


if __name__ == "__main__":
    main()