"""把原始消息汇总成周报需要的统计量。"""
import re
from collections import Counter
from datetime import datetime, timedelta


def count_by_author(messages):
    """每个人发了多少条消息。"""
    return Counter(m["sender"] for m in messages)


def count_words(messages):
    """每个人一共写了多少字（粗略按空白切分）。"""
    out = Counter()
    for m in messages:
        out[m["sender"]] += len(m["text"].split())
    return out


def top_contributors(counts, n=3):
    """按数量取前 n 名，发言最多的排在最前面。

    数量相同时按名字排序，保证结果稳定可复现。
    """
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [name for name, _ in ranked[:n]]


def _parse_ts(value):
    """把消息时间戳解析成 datetime。"""
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def parse_since(value):
    """解析 --since 的取值。

    支持：
    - ISO 日期/时间，如 ``2026-08-13`` 或 ``2026-08-13T09:00:00``
    - 相对写法 ``7d`` / ``1w``，表示“距今 N 天/周”（1w 等于 7d）

    返回 datetime；value 为空时返回 None。
    """
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    value = str(value).strip()
    m = re.fullmatch(r"(\d+)([dw])", value)
    if m:
        amount = int(m.group(1))
        days = amount * 7 if m.group(2) == "w" else amount
        return datetime.now() - timedelta(days=days)
    return _parse_ts(value)


def filter_since(messages, since):
    """只保留时间戳不早于 since 的消息。

    since 可以是 datetime、ISO 字符串或 ``7d``/``1w`` 这类相对写法；
    为 None 时原样返回全部消息。
    """
    cutoff = parse_since(since)
    if cutoff is None:
        return list(messages)
    return [m for m in messages if _parse_ts(m["ts"]) >= cutoff]


def collect_topics(messages):
    """抽出被 # 标记的话题。"""
    topics = Counter()
    for m in messages:
        for token in m["text"].split():
            if token.startswith("#") and len(token) > 1:
                topics[token[1:]] += 1
    return topics