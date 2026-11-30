"""命令行入口：python -m oncall_digest.cli --day 2026-08-17"""
import argparse

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        resolve_latency, severity_breakdown)
from .format import render_digest, render_wecom_card
from .load import load_alerts


def build_parser():
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None,
                        help="只统计某个组，如 交易组 / 基础架构组")
    parser.add_argument("--format", dest="fmt", choices=("markdown", "wecom"),
                        default="markdown",
                        help="输出格式：markdown（默认）或 wecom（企业微信机器人卡片）")
    parser.add_argument("--wecom", action="store_true",
                        help="等价于 --format wecom")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    alerts = load_alerts(args.day, team=args.team)
    day = args.day or "全部记录"
    if args.team:
        day = f"{day} · {args.team}"

    common = (day, len(alerts), count_by_assignee(alerts),
              resolve_latency(alerts), busiest_hour(alerts),
              severity_breakdown(alerts))
    if args.wecom or args.fmt == "wecom":
        print(render_wecom_card(*common, ack=ack_latency(alerts)))
    else:
        print(render_digest(*common))


if __name__ == "__main__":
    main()