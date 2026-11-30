"""命令行入口：python -m oncall_digest.cli --day 2026-08-17 --team 交易组"""
import argparse

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        resolve_latency, severity_breakdown)
from .format import render_digest, render_wecom_card
from .load import load_alerts


def main():
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None, help="只统计某个组，如 交易组")
    parser.add_argument("--format", choices=["wecom", "markdown"], default="wecom",
                        help="输出格式：wecom 为机器人卡片（默认），markdown 为纯文本日报")
    args = parser.parse_args()

    alerts = load_alerts(args.day, team=args.team)
    day_label = args.day or "全部记录"

    common = (
        day_label,
        len(alerts),
        count_by_assignee(alerts),
        resolve_latency(alerts),
        busiest_hour(alerts),
        severity_breakdown(alerts),
    )

    if args.format == "markdown":
        print(render_digest(*common))
    else:
        print(render_wecom_card(*common,
                                ack=ack_latency(alerts),
                                team=args.team))


if __name__ == "__main__":
    main()