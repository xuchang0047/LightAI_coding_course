"""命令行入口：python -m oncall_digest.cli --day 2026-08-17 --team 交易组"""
import argparse
import json

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        resolve_latency, severity_breakdown)
from .format import render_digest, render_wecom_card
from .load import load_alerts


def main():
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None, help="只看某个组，例如 交易组")
    parser.add_argument(
        "--format",
        choices=("card", "markdown"),
        default="card",
        help="输出格式：card=企业微信机器人卡片（默认），markdown=Markdown 日报",
    )
    args = parser.parse_args()

    alerts = load_alerts(args.day, team=args.team)

    if args.format == "markdown":
        print(render_digest(
            args.day or "全部记录",
            len(alerts),
            count_by_assignee(alerts),
            resolve_latency(alerts),
            busiest_hour(alerts),
            severity_breakdown(alerts),
        ))
        return

    card = render_wecom_card(
        args.day or "全部记录",
        len(alerts),
        count_by_assignee(alerts),
        resolve_latency(alerts),
        busiest_hour(alerts),
        severity_breakdown(alerts),
        ack=ack_latency(alerts),
        team=args.team,
    )
    # 直接可推送到企业微信机器人 webhook 的 JSON。
    print(json.dumps(card, ensure_ascii=False))


if __name__ == "__main__":
    main()