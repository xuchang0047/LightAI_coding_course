"""命令行入口：python -m oncall_digest.cli --day 2026-08-17 [--team 交易组] [--format wechat]"""
import argparse

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        resolve_latency, severity_breakdown)
from .format import render_digest, render_wechat_card
from .load import load_alerts


def build_parser():
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None, help="只统计某个组，如 交易组")
    parser.add_argument("--format", default="markdown", choices=["markdown", "wechat"],
                        dest="fmt", help="输出格式：markdown（默认）或 wechat（企业微信机器人卡片）")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    alerts = load_alerts(args.day, team=args.team)
    day = args.day or "全部记录"
    if args.team:
        day = f"{day} · {args.team}"

    total = len(alerts)
    calls = count_by_assignee(alerts)
    responsed = ack_latency(alerts)
    resume = resolve_latency(alerts)
    busiest = busiest_hour(alerts)
    severities = severity_breakdown(alerts)

    if args.fmt == "wechat":
        print(render_wechat_card(day, total, calls, responsed, busiest,
                                 severities, team=None))
    else:
        print(render_digest(day, total, calls, resume, busiest, severities))


if __name__ == "__main__":
    main()