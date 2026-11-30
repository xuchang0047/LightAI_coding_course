"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse

from .fetch import fetch_messages
from .render import render, render_card_json
from .summarize import collect_topics, count_by_author, top_contributors

FORMATS = ("markdown", "card")


def build_parser():
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help=(
            "只统计该时间之后（含）的消息。支持 ISO 时间点"
            "（2026-08-12、2026-08-12T09:00:00）和相对时长（7d、1w、24h、30m）"
        ),
    )
    parser.add_argument(
        "--format",
        dest="fmt",
        choices=FORMATS,
        default="markdown",
        help="输出格式：markdown（默认）或 card（飞书消息卡片 JSON，可直接推送）",
    )
    parser.add_argument(
        "--card",
        action="store_true",
        help="等价于 --format card",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    fmt = "card" if args.card else args.fmt

    try:
        messages = fetch_messages(args.chat, since=args.since)
    except ValueError as exc:  # --since 写法不对时给个友好提示，而不是抛栈
        parser.error(str(exc))

    counts = count_by_author(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)

    if fmt == "card":
        print(render_card_json(args.name, len(messages), top, topics))
    else:
        print(render(args.name, len(messages), top, topics), end="")


if __name__ == "__main__":
    main()