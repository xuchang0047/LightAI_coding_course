"""把原始消息汇总成周报需要的统计量。"""
import re
from collections import Counter
from datetime import date, datetime, timedelta

# 相对时长的单位换算，供 --since 7d / 1w / 24h / 30m 这类写法使用。
_UNIT_SECONDS = {"m": 60, "h": 60 * 60, "d": 24 * 60 * 60, "w": 7 * 24 * 60 * 60}


def _as_naive(dt):
    """统一成不带时区的 datetime，方便直接比较大小。"""
    if dt.tzinfo is not None:
        dt = dt.astimezone().replace(tzinfo=None)
    return dt


def parse_ts(value):
    """把消息里的时间戳解析成 datetime。

    支持 ``datetime`` / ``date`` 对象和 ``2026-08-11T09:00:00``、
    ``2026-08-11``、``2026-08-11T09:00:00Z``、``2026-08-11 09:00:00``
    等 ISO 风格字符串。
    """
    if isinstance(value, datetime):
        return _as_naive(value)
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    text = str(value).strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        return _as_naive(datetime.fromisoformat(text))
    except ValueError:
        raise ValueError(f"无法解析时间：{value!r}") from None


def parse_since(value, now=None):
    """把 ``--since`` 的值解析成截止时间点；``None``/空串返回 ``None``。

    支持三种写法：

    * ISO 时间点：``2026-08-12``、``2026-08-12T09:00:00``
    * 相对时长：``7d``、``1w``、``24h``、``30m``（相对 ``now``，默认当前时间）
    * ``datetime`` / ``date`` 对象
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, (datetime, date)):
        return parse_ts(value)
    text = str(value).strip()
    match = re.fullmatch(r"(\d+)\s*([mhdw])", text, re.IGNORECASE)
    if match:
        base = parse_ts(now) if now is not None else datetime.now()
        seconds = int(match.group(1)) * _UNIT_SECONDS[match.group(2).lower()]
        return base - timedelta(seconds=seconds)
    return parse_ts(text)


def filter_since(messages, since=None, now=None):
    """只保留 ``since``（含）之后的消息。

    ``since`` 为 ``None`` 时原样返回一份列表；没有 ``ts`` 字段的消息无法判断
    时间，按“保留”处理，避免静默丢数据。
    """
    cutoff = parse_since(since, now=now)
    if cutoff is None:
        return list(messages)
    kept = []
    for message in messages:
        ts = message.get("ts")
        if ts is None or parse_ts(ts) >= cutoff:
            kept.append(message)
    return kept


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
    """按消息数从多到少取前 n 名（数量相同按名字排序，保证结果稳定）。"""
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