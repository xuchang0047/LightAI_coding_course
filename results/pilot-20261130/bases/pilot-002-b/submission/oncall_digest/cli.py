"""命令行入口：python -m oncall_digest.cli --day 2026-08-17"""
import argparse
import json

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        resolve_latency, severity_breakdown)
from .format import render_digest, render_wecom_card
from .load import load_alerts


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None,
                        help="只统计某个组，如 交易组 / 基础架构组")
    parser.add_argument("--format", choices=("markdown", "wecom"), default="markdown",
                        help="markdown（默认，终端/文档用）或 wecom（企业微信机器人消息体）")
    args = parser.parse_args(argv)

    alerts = load_alerts(args.day, team=args.team)
    title = args.day or "全部记录"
    if args.team:
        title = f"{title} · {args.team}"

    if args.format == "wecom":
        # msgtype=markdown 的消息体，直接 POST 到群机器人 webhook 即可
        print(json.dumps(render_wecom_card(
            title,
            len(alerts),
            count_by_assignee(alerts),
            ack_latency(alerts),
            resolve_latency(alerts),
            busiest_hour(alerts),
            severity_breakdown(alerts),
        ), ensure_ascii=False, indent=2))
        return

    print(render_digest(
        title,
        len(alerts),
        count_by_assignee(alerts),
        resolve_latency(alerts),
        busiest_hour(alerts),
        severity_breakdown(alerts),
    ))


if __name__ == "__main__":
    main()