"""从飞书群拉取消息。测试环境下走本地样例数据，不打网络。"""
import datetime as dt
import json
import os
import pathlib
import re

SAMPLE = pathlib.Path(__file__).parent.parent / "sample_data" / "messages.json"

# "7d" / "24h" / "2w" / "30m" 这类相对时间写法
_RELATIVE_RE = re.compile(r"^\s*(\d+)\s*([dhwm])\s*$", re.IGNORECASE)
_RELATIVE_UNITS = {
    "m": dt.timedelta(minutes=1),
    "h": dt.timedelta(hours=1),
    "d": dt.timedelta(days=1),
    "w": dt.timedelta(weeks=1),
}


def parse_timestamp(value):
    """把消息里的 ts 解析成 datetime。支持 ISO 字符串与已是 datetime 的值。"""
    if isinstance(value, dt.datetime):
        return value
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value)
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return dt.datetime.fromisoformat(text)
    except ValueError:
        # 只给了日期
        return dt.datetime.strptime(text[:10], "%Y-%m-%d")


def resolve_since(since, messages=None):
    """把 --since 的取值换算成一个绝对时间点（不含时区处理，按原样比较）。

    支持三种写法：

    * 绝对时间：``2026-08-13``、``2026-08-13T09:00:00``
    * 相对时间：``7d`` / ``24h`` / ``2w`` / ``90m``，相对**最新一条消息**计算
      （离线样例数据的时间可能离"现在"很远，所以不拿当前时间当锚点）
    * ``datetime`` 对象：原样返回

    返回 ``None`` 表示不做过滤。
    """
    if since is None:
        return None
    if isinstance(since, dt.datetime):
        return since
    if isinstance(since, (int, float)) and not isinstance(since, bool):
        return dt.datetime.fromtimestamp(since)

    text = str(since).strip()
    if not text:
        return None

    m = _RELATIVE_RE.match(text)
    if m:
        amount, unit = int(m.group(1)), m.group(2).lower()
        delta = _RELATIVE_UNITS[unit] * amount
        anchor = latest_timestamp(messages) if messages else None
        if anchor is None:
            anchor = dt.datetime.now()
        return anchor - delta

    return parse_timestamp(text)


def latest_timestamp(messages):
    """返回消息里最新的时间点，没有消息时返回 None。"""
    stamps = [parse_timestamp(m["ts"]) for m in messages or [] if m.get("ts") is not None]
    return max(stamps) if stamps else None


def filter_since(messages, since):
    """保留 ts >= since 的消息；since 为 None 时原样返回。"""
    cutoff = resolve_since(since, messages)
    if cutoff is None:
        return list(messages)
    kept = []
    for m in messages:
        if m.get("ts") is None:
            continue
        try:
            ts = parse_timestamp(m["ts"])
        except (ValueError, TypeError):
            # 时间读不出来就保守地留下，别悄悄丢消息
            kept.append(m)
            continue
        if ts >= cutoff:
            kept.append(m)
    return kept


def fetch_messages(chat_id, since=None):
    """返回消息列表。

    线上走 lark-cli；本地/测试环境读 sample_data。
    ``since`` 可以是 "7d"、"2026-08-13" 或 datetime，见 :func:`resolve_since`。
    """
    if os.environ.get("WEEKLY_REPORT_OFFLINE", "1") == "1":
        messages = json.loads(SAMPLE.read_text(encoding="utf-8"))
        return filter_since(messages, since)
    raise NotImplementedError("在线拉取尚未接入，见 Issue #4")