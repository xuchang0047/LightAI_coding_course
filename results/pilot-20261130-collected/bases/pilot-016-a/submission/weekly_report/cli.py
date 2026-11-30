"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse

from .fetch import fetch_messages
from .render import render, render_card
from .summarize import (collect_topics, count_by_author, parse_since,
                        top_contributors)


def main():
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help="只统计该时间之后的消息，如 2026-08-11、2026-08-11T09:00:00 或 7d（最近 7 天）",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "card"),
        default="markdown",
        help="输出格式：markdown（默认）或 card（飞书卡片 JSON，可直接推送）",
    )
    args = parser.parse_args()

    if args.since is not None:
        # 提前校验，给出友好的报错而不是在 fetch 里抛栈
        try:
            parse_since(args.since)
        except ValueError as exc:
            parser.error(str(exc))

    messages = fetch_messages(args.chat, since=args.since)
    counts = count_by_author(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)

    if args.format == "card":
        print(render_card(args.name, len(messages), top, topics, since=args.since))
    else:
        print(render(args.name, len(messages), top, topics, since=args.since))


if __name__ == "__main__":
    main()