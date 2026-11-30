"""命令行入口：python -m weekly_report.cli --chat <id>"""
import argparse

from .fetch import fetch_messages
from .render import render, render_card_json
from .summarize import (collect_topics, count_by_author, filter_since,
                        parse_since, top_contributors)


def _since_arg(value):
    """argparse 的 type 回调：尽早校验 --since，报错时给出友好提示。"""
    try:
        parse_since(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        type=_since_arg,
        help="只统计该时间之后的消息，如 2026-08-13、7d、1w（默认统计全部）",
    )
    parser.add_argument(
        "--format",
        choices=("card", "markdown"),
        default="card",
        help="输出格式：card=飞书卡片 JSON（默认），markdown=Markdown 周报",
    )
    args = parser.parse_args(argv)

    messages = fetch_messages(args.chat, since=args.since)
    # fetch 已经按 since 过滤过；这里再兜一次，保证换数据源也不会漏。
    messages = filter_since(messages, args.since)

    counts = count_by_author(messages)
    total = len(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)

    if args.format == "markdown":
        print(render(args.name, total, top, topics), end="")
    else:
        print(render_card_json(args.name, total, top, topics, indent=2))


if __name__ == "__main__":
    main()