"""从飞书群拉取消息。测试环境下走本地样例数据，不打网络。"""
import json
import os
import pathlib
import re
from datetime import datetime, timedelta

SAMPLE = pathlib.Path(__file__).parent.parent / "sample_data" / "messages.json"

_DURATION = re.compile(r"^(\d+)([dhm])$")
_UNIT = {"d": "days", "h": "hours", "m": "minutes"}


def parse_ts(value):
    return datetime.fromisoformat(value)


def latest_ts(messages):
    """消息里最新的时间戳，用来做「最近一周」的相对基准。"""
    ts = [parse_ts(m["ts"]) for m in messages if m.get("ts")]
    return max(ts) if ts else None


def resolve_since(since, reference):
    """把 --since 的取值解析成具体的时间点。

    支持相对时长（``7d`` / ``24h`` / ``30m``）和 ISO 日期或时间
    （``2026-08-09`` / ``2026-08-09T12:00:00``）。
    相对时长以 ``reference`` 为基准；不传 ``since`` 时返回 ``None``（不过滤）。
    """
    if since is None or since == "":
        return None
    spec = str(since).strip()
    m = _DURATION.match(spec)
    if m:
        if reference is None:
            raise ValueError("相对时长的 --since 需要至少一条带时间戳的消息作为基准")
        amount, unit = int(m.group(1)), m.group(2)
        return reference - timedelta(**{_UNIT[unit]: amount})
    try:
        return datetime.fromisoformat(spec)
    except ValueError:
        raise ValueError(
            f"无法识别的 --since 取值：{since!r}（示例：7d、24h、2026-08-09）"
        ) from None


def filter_since(messages, since, reference=None):
    """只保留 ``ts`` 不早于起点的消息。没有 ``ts`` 的消息原样保留。"""
    if reference is None:
        reference = latest_ts(messages)
    cutoff = resolve_since(since, reference)
    if cutoff is None:
        return messages
    return [m for m in messages if not m.get("ts") or parse_ts(m["ts"]) >= cutoff]


def fetch_messages(chat_id, since=None):
    """返回消息列表。

    线上走 lark-cli；本地/测试环境读 sample_data。
    ``since`` 见 :func:`resolve_since`，只返回该时间点之后的消息。
    """
    if os.environ.get("WEEKLY_REPORT_OFFLINE", "1") == "1":
        messages = json.loads(SAMPLE.read_text(encoding="utf-8"))
    else:
        raise NotImplementedError("在线拉取尚未接入，见 Issue #4")
    return filter_since(messages, since)