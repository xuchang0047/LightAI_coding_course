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

    数量相同时保持 Counter 里的原始顺序（即消息中首次出现的顺序），
    这样同样的输入总是得到同样的周报。
    """
    ranked = sorted(counts.items(), key=lambda kv: -kv[1])
    return [name for name, _ in ranked[:n]]


def collect_topics(messages):
    """抽出被 # 标记的话题。"""
    topics = Counter()
    for m in messages:
        for token in m["text"].split():
            if token.startswith("#") and len(token) > 1:
                topics[token[1:]] += 1
    return topics


_RELATIVE_RE = re.compile(r"^(\d+)\s*([dhw])$")


def parse_timestamp(value):
    """把消息里的 ts 解析成 datetime。"""
    return datetime.fromisoformat(value)


def resolve_since(since, messages=None):
    """把 ``--since`` 的取值解析成一个 datetime 下界。

    支持三种写法：

    * 绝对时间：``2026-08-12``、``2026-08-12T09:00:00``
    * 相对时间：``7d`` / ``12h`` / ``1w``，相对"最近一条消息"的时间
      （离线样例数据里没有"现在"，用最新消息当基准才可复现）
    * 相对时间在没有任何消息时退回当前时间

    返回 ``None`` 表示不过滤。
    """
    if since is None or str(since).strip() == "":
        return None

    text = str(since).strip()
    match = _RELATIVE_RE.match(text)
    if match:
        amount, unit = int(match.group(1)), match.group(2)
        delta = {
            "h": timedelta(hours=amount),
            "d": timedelta(days=amount),
            "w": timedelta(weeks=amount),
        }[unit]
        if messages:
            reference = max(parse_timestamp(m["ts"]) for m in messages)
        else:
            reference = datetime.now()
        return reference - delta

    try:
        return datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(
            f"无法识别的 --since 取值：{since!r}（可用 2026-08-12 或 7d/12h/1w）"
        ) from exc


def filter_since(messages, since):
    """只保留时间不早于 ``since`` 的消息。``since`` 为空时原样返回。"""
    cutoff = resolve_since(since, messages)
    if cutoff is None:
        return list(messages)
    return [m for m in messages if parse_timestamp(m["ts"]) >= cutoff]