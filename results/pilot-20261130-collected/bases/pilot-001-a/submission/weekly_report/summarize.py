"""把原始消息汇总成周报需要的统计量。"""
import datetime as _dt
import re
from collections import Counter

_TS_FORMATS = ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d")
_RELATIVE = re.compile(r"^(\d+)\s*([dwmy])$")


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

    数量相同时按作者在 ``counts`` 中的出现顺序排列（Counter 保序），
    因此结果稳定可复现。
    """
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    return [name for name, _ in ranked[:n]]


def collect_topics(messages):
    """抽出被 # 标记的话题。"""
    topics = Counter()
    for m in messages:
        for token in m["text"].split():
            if token.startswith("#") and len(token) > 1:
                topics[token[1:]] += 1
    return topics


def parse_ts(value):
    """把消息里的时间戳字符串解析成 ``datetime``。

    无法解析时返回 ``None``（调用方自行决定要不要保留这条消息）。
    """
    if isinstance(value, _dt.datetime):
        return value
    if isinstance(value, _dt.date):
        return _dt.datetime(value.year, value.month, value.day)
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    # 兼容 "Z" 结尾和带时区偏移的 ISO 时间，统一按本地 naive 时间比较。
    if text.endswith("Z"):
        text = text[:-1]
    try:
        return _dt.datetime.fromisoformat(text)
    except ValueError:
        pass
    for fmt in _TS_FORMATS:
        try:
            return _dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def parse_since(since, now=None):
    """把 ``--since`` 的取值解析成 ``datetime``。

    支持三种写法：

    * 绝对时间：``2026-08-13``、``2026-08-13T09:00:00``
    * ``datetime`` / ``date`` 对象
    * 相对时间：``7d``（天）、``1w``（周）、``2h``（小时）、``30m``（分钟）

    相对时间以 ``now``（默认当前时间）为基准往回推。
    """
    if since is None:
        return None
    if isinstance(since, _dt.datetime):
        return since
    if isinstance(since, _dt.date):
        return _dt.datetime(since.year, since.month, since.day)
    if not isinstance(since, str):
        raise ValueError(f"无法解析 --since: {since!r}")

    text = since.strip()
    if not text:
        return None

    base = now or _dt.datetime.now()
    if isinstance(base, _dt.date) and not isinstance(base, _dt.datetime):
        base = _dt.datetime(base.year, base.month, base.day)

    match = _RELATIVE.match(text)
    if match:
        amount = int(match.group(1))
        unit = match.group(2)
        if unit == "d":
            return base - _dt.timedelta(days=amount)
        if unit == "w":
            return base - _dt.timedelta(weeks=amount)
        if unit == "h":
            return base - _dt.timedelta(hours=amount)
        # unit == "m"
        return base - _dt.timedelta(minutes=amount)

    parsed = parse_ts(text)
    if parsed is None:
        raise ValueError(
            f"无法解析 --since: {since!r}（可用 2026-08-13 / 7d / 1w 等写法）"
        )
    return parsed


def filter_since(messages, since, now=None):
    """只保留 ``ts`` 不早于 ``since`` 的消息。

    ``since`` 为 ``None`` 时原样返回。没有 ``ts`` 字段（或时间无法解析）
    的消息会被保留，避免因为格式问题悄悄丢数据。
    """
    cutoff = parse_since(since, now=now)
    if cutoff is None:
        return list(messages)

    kept = []
    for m in messages:
        ts = parse_ts(m.get("ts")) if isinstance(m, dict) else None
        if ts is None or ts >= cutoff:
            kept.append(m)
    return kept