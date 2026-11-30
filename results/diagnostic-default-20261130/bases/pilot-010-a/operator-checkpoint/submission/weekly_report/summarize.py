"""把原始消息汇总成周报需要的统计量。"""
import re
from collections import Counter
from datetime import datetime, timedelta

# 允许的消息时间戳格式（除 ISO 之外还会兜底尝试这些）。
_TS_FORMATS = (
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)

# 相对时长：7d / 36h / 2w / 30m / 45s
_RELATIVE_RE = re.compile(r"^(\d+)\s*([smhdw])$")

_UNIT_SECONDS = {
    "s": 1,
    "m": 60,
    "h": 60 * 60,
    "d": 24 * 60 * 60,
    "w": 7 * 24 * 60 * 60,
}


def parse_ts(value):
    """把消息里的时间戳解析成 naive ``datetime``。

    支持 ``datetime``、epoch 秒/毫秒（int/float/纯数字字符串）以及常见 ISO 文本。
    解析不出来时返回 ``None``。
    """
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        # 13 位当成毫秒，10 位当成秒。
        return datetime.fromtimestamp(value / 1000 if value > 1e11 else value)
    if not isinstance(value, str):
        return None

    text = value.strip()
    if not text:
        return None
    if text.isdigit():
        return parse_ts(int(text))

    # 统一处理末尾的 Z / 时区偏移，本工具只按本地 naive 时间比较。
    if text.endswith(("Z", "z")):
        text = text[:-1]
    text = re.sub(r"([+-]\d{2}:?\d{2})$", "", text)
    text = text.replace("/", "-")

    for fmt in _TS_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text).replace(tzinfo=None)
    except ValueError:
        return None


def parse_since(value, anchor=None):
    """把 ``--since`` 的取值解析成 naive ``datetime`` 阈值。

    接受三种写法：

    * ``None`` / 空字符串 → 返回 ``None``（不过滤）
    * 相对时长 ``"7d"``、``"36h"``、``"2w"``、``"30m"``、``"45s"``，
      以 ``anchor``（默认当前时间）为基准往前推
    * 绝对时间，如 ``"2026-08-13"``、``"2026-08-13T09:00:00"``、epoch 秒

    无法解析时抛 ``ValueError``，方便命令行直接报错。
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, str) and not value.strip():
        return None

    if isinstance(value, str):
        matched = _RELATIVE_RE.match(value.strip().lower())
        if matched:
            amount, unit = int(matched.group(1)), matched.group(2)
            base = anchor or datetime.now()
            if isinstance(base, datetime):
                base = base.replace(tzinfo=None)
            return base - timedelta(seconds=amount * _UNIT_SECONDS[unit])

    parsed = parse_ts(value)
    if parsed is None:
        raise ValueError(
            f"无法解析时间 {value!r}，请用 2026-08-13 / 2026-08-13T09:00:00 或 7d、36h 这类写法"
        )
    return parsed


def filter_since(messages, since, anchor=None):
    """只保留时间戳不早于 ``since`` 的消息。

    ``since`` 为 ``None`` 时原样返回全部消息；没有（或解析不出）时间戳的消息
    在按时间过滤时会被丢弃，因为无法确认它属于统计窗口。
    """
    if since is None:
        return list(messages)

    threshold = parse_since(since, anchor=anchor)
    if threshold is None:
        return list(messages)

    kept = []
    for m in messages:
        ts = parse_ts(m.get("ts"))
        if ts is not None and ts >= threshold:
            kept.append(m)
    return kept


# 语义更直白的别名，方便调用方按需选名字。
filter_messages_since = filter_since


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
    """按消息数从多到少取前 n 名。

    数量相同时按名字排序，保证多次运行结果稳定（之前这里是升序排序，
    导致最不活跃的人排在最前面，见 Issue #7）。
    """
    if n is not None and n <= 0:
        return []
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    if n is None:
        return [name for name, _ in ranked]
    return [name for name, _ in ranked[:n]]


def collect_topics(messages):
    """抽出被 # 标记的话题。"""
    topics = Counter()
    for m in messages:
        for token in m["text"].split():
            token = token.strip("，,。.；;：:！!？?）)】]\"'")
            if token.startswith("#") and len(token) > 1:
                topics[token[1:]] += 1
    return topics