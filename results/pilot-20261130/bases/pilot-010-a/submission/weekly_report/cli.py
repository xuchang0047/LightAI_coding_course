"""命令行入口：

    python -m weekly_report.cli --chat <id>              # 输出 Markdown
    python -m weekly_report.cli --since 7d               # 只统计最近 7 天
    python -m weekly_report.cli --format card            # 输出飞书卡片 JSON
    python -m weekly_report.cli --format card --out card.json
"""
import argparse
import re
from datetime import datetime, timedelta

from .fetch import fetch_messages
from .render import render, render_card_json
from .summarize import collect_topics, count_by_author, top_contributors

_RELATIVE_RE = re.compile(r"^(\d+)([dhw])$")


def resolve_since(value, now=None):
    """把 --since 的取值解析成 datetime。

    支持相对写法（7d / 12h / 2w，相对当前时间）以及 ISO 日期或时间字符串
    （2026-08-13、2026-08-13T09:00:00）。空值返回 None，表示不限时间。
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None

    match = _RELATIVE_RE.match(text)
    if match:
        amount, unit = int(match.group(1)), match.group(2)
        delta = {
            "h": timedelta(hours=amount),
            "d": timedelta(days=amount),
            "w": timedelta(weeks=amount),
        }[unit]
        return (now or datetime.now()) - delta

    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        raise ValueError(
            f"无法解析 --since={value!r}，请用 7d / 2w 这类相对写法，"
            "或 2026-08-13 这样的 ISO 日期"
        )


def build_parser():
    parser = argparse.ArgumentParser(description="生成飞书群周报")
    parser.add_argument("--chat", default="demo-chat", help="群 ID")
    parser.add_argument("--name", default="研发一组", help="群名，用于标题")
    parser.add_argument(
        "--since",
        default=None,
        help="只统计该时间之后的消息，如 7d（最近一周）或 2026-08-13",
    )
    parser.add_argument(
        "--format",
        dest="fmt",
        choices=["markdown", "card"],
        default="markdown",
        help="输出格式：markdown（默认）或 card（飞书消息卡片 JSON）",
    )
    parser.add_argument("--out", default=None, help="写入文件，默认打印到 stdout")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    try:
        since = resolve_since(args.since)
    except ValueError as exc:
        raise SystemExit(str(exc))

    messages = fetch_messages(args.chat, since=since)
    counts = count_by_author(messages)
    top = top_contributors(counts)
    topics = collect_topics(messages)

    since_label = args.since if args.since else None
    if args.fmt == "card":
        output = render_card_json(args.name, len(messages), top, topics, since=since_label)
    else:
        output = render(args.name, len(messages), top, topics, since=since_label)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(output)
    else:
        print(output, end="" if output.endswith("\n") else "\n")


if __name__ == "__main__":
    main()