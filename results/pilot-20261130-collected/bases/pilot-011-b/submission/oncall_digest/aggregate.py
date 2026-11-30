"""把原始告警记录汇总成日报需要的统计量。"""
from collections import Counter, defaultdict
from datetime import datetime


def _minutes_between(start, end):
    """两个 ISO 时间戳之间相差多少分钟。

    这里走 datetime 而不是直接拿时间部分相减，是因为告警经常跨零点——
    23:58 触发、次日 00:04 认领，只看时分会算出负数。
    """
    delta = datetime.fromisoformat(end) - datetime.fromisoformat(start)
    return delta.total_seconds() / 60


def _average_by_assignee(alerts, end_field):
    """按人求平均耗时。end_field 缺失的记录直接跳过，未闭环的告警不该拉低平均值。"""
    buckets = defaultdict(list)
    for a in alerts:
        if not a.get(end_field):
            continue
        buckets[a["assignee"]].append(_minutes_between(a["fired_at"], a[end_field]))
    return {name: sum(v) / len(v) for name, v in buckets.items()}


def count_by_assignee(alerts):
    """每个人被呼叫了多少次。"""
    return Counter(a["assignee"] for a in alerts)


def ack_latency(alerts):
    """每个人从告警触发到认领的平均分钟数。"""
    return _average_by_assignee(alerts, "acked_at")


def resolve_latency(alerts):
    """每个人从告警触发到关闭的平均分钟数。"""
    return _average_by_assignee(alerts, "resolved_at")


def hour_of(fired_at):
    """从 ISO 时间戳里取出"几点"，返回 00-23 的两位字符串。

    之前这里错取了日期部分（2026-08-17），于是"最忙时段"显示成了日期。
    """
    if not fired_at:
        return None
    # 先按 T 切，兼容带时区/毫秒的写法；万一格式怪，再退回 datetime 解析
    _, _, rest = fired_at.partition("T")
    if len(rest) >= 2 and rest[:2].isdigit():
        return rest[:2]
    return datetime.fromisoformat(fired_at).strftime("%H")


def hourly_breakdown(alerts):
    """按小时（00-23）统计告警条数。"""
    return Counter(h for h in (hour_of(a.get("fired_at")) for a in alerts) if h)


def busiest_hour(alerts):
    """哪个小时告警最多，返回 00-23 的两位字符串；没有告警时返回 None。

    并列最多时取更早的那个小时，保证结果稳定。
    """
    hours = hourly_breakdown(alerts)
    if not hours:
        return None
    return min(hours.items(), key=lambda kv: (-kv[1], kv[0]))[0]


def severity_breakdown(alerts):
    """告警按严重级别的分布。"""
    return Counter(a["severity"] for a in alerts)


def team_breakdown(alerts):
    """告警按组的分布。"""
    return Counter(a.get("team") or "（未分组）" for a in alerts)