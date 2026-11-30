"""把原始消息汇总成周报需要的统计量。"""
from collections import Counter
from datetime import date, datetime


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

    数量相同时按昵称字典序，保证输出稳定（不依赖 dict 的插入顺序）。
    """
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [name for name, _ in ranked[:n]]


def collect_topics(messages):
    """抽出被 # 标记的话题。"""
    topics = Counter()
    for m in messages:
        for token in m["text"].split():
            if token.startswith("#") and len(token) > 1:
                topics[token[1:]] += 1
    return topics


def _parse_ts(value):
    """把时间戳解析成 datetime。支持 datetime / date / ISO 字符串。"""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        # 兼容只写日期的 ISO 串
        return datetime.strptime(text, "%Y-%m-%d")


def _to_naive(dt):
    """样例数据是 naive 时间；带时区的输入统一去掉时区后再比较。"""
    if dt.tzinfo is not None:
        return dt.replace(tzinfo=None)
    return dt


def filter_since(messages, since):
    """只保留 ts >= since 的消息。

    since 可以是 datetime / date / ISO 字符串；为 None 时原样返回。
    没有 ts 字段的消息在按时间筛选时会被丢弃。
    """
    if since is None:
        return list(messages)
    cutoff = _to_naive(_parse_ts(since))
    out = []
    for m in messages:
        ts = m.get("ts")
        if ts is None:
            continue
        if _to_naive(_parse_ts(ts)) >= cutoff:
            out.append(m)
    return out