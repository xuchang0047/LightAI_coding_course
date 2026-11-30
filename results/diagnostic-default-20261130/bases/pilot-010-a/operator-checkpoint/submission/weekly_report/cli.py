"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse
import sys
from datetime import datetime

from . import __version__
from .fetch import fetch_messages
from .render import render, render_card_json
from .summarize import (collect_topics, count_by_author, parse_since,
                        top_contributors)


def build_parser():
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help="只统计该时间之后的消息：2026-08-13 / 2026-08-13T09:00:00，或 7d、36h、2w 这类相对时长",
    )
    parser.add_argument(
        "--top", type=int, default=3, help="活跃贡献者展示人数，默认 3"
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "card", "json"],
        default="markdown",
        help="markdown=Markdown 周报（默认），card/json=飞书卡片 JSON",
    )
    parser.add_argument(
        "--now",
        default=None,
        help="调试用：指定计算 7d 这类相对时长时的基准时间",
    )
    parser.add_argument("--version", action="version", version=f"weekly-report {__version__}")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        anchor = parse_since(args.now) if args.now else None
        if anchor is None and args.since is not None:
            # 相对时长（7d 之类）以当前时间为基准。
            anchor = datetime.now()
        messages = fetch_messages(args.chat, since=args.since, anchor=anchor)
    except ValueError as exc:
        parser.error(str(exc))

    counts = count_by_author(messages)
    top = top_contributors(counts, n=args.top)
    topics = collect_topics(messages)

    if args.format == "markdown":
        print(render(args.name, len(messages), top, topics))
    else:
        print(render_card_json(args.name, len(messages), top, topics))
    return 0


if __name__ == "__main__":
    sys.exit(main())