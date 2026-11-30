"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse

from .fetch import fetch_messages
from .render import render, render_card
from .summarize import collect_topics, count_by_author, top_contributors


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help="只统计该时间点之后的消息：相对时长（7d/24h/30m）或 ISO 日期（2026-08-09）；默认统计全部",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "card"),
        default="markdown",
        help="输出格式：markdown（默认）或 card（飞书消息卡片 JSON）",
    )
    args = parser.parse_args(argv)

    try:
        messages = fetch_messages(args.chat, since=args.since)
    except ValueError as exc:
        parser.error(str(exc))

    counts = count_by_author(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)
    if args.format == "card":
        print(render_card(args.name, len(messages), top, topics), end="")
    else:
        print(render(args.name, len(messages), top, topics), end="")


if __name__ == "__main__":
    main()