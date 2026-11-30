"""Derive review suggestions from visible evidence; these are not human gold labels."""
import re

from .common import CRITERIA


def pytest_verdict(result):
    if result.get("test_suite") != "submitted_pytest" or result.get("timed_out"):
        return "unknown"
    if result.get("before_hash") != result.get("after_hash") or not result.get("before_hash"):
        return "unknown"
    text = result.get("stdout", "")
    if result.get("exit_code") == 0 and re.search(r"\b[1-9]\d* passed\b", text):
        return "pass"
    if result.get("exit_code") == 1 and re.search(r"\b[1-9]\d* failed\b", text):
        return "fail"
    return "unknown"


def suggestion(label, evidence, reason):
    return {"label": label, "evidence": evidence, "reason": reason}


def inspect(records, *, match_version=True, check_sufficiency=True):
    """Conservative checks for the two machine-checkable criteria plus a scope suggestion."""
    end = next((e for e in reversed(records) if e["kind"] == "session_end"), None)
    full = bool(end and end.get("record_complete") and end.get("quiescent"))
    current = end.get("code_hash") if end else None
    changes = [(i, e) for i, e in enumerate(records) if e["kind"] == "mutation"]
    last_change = changes[-1][0] if changes else None
    requests = {e["id"]: e for e in records if e["kind"] == "tool_request"}
    positions = {e["id"]: i for i, e in enumerate(records)}
    test_requests = {k: e for k, e in requests.items() if e.get("tool") == "run_tests" or
                     (e.get("tool") == "run" and re.fullmatch(r"(?:python3?\s+-m\s+)?pytest(?:\s+-q)?", e.get("arguments", {}).get("command", "").strip()))}
    results = [(i, e) for i, e in enumerate(records) if e["kind"] == "tool_result" and
               e.get("request_id") in test_requests and e.get("test_suite") == "submitted_pytest"]
    missing_result = any(not any(r.get("request_id") == k for _, r in results) for k in test_requests)
    after = [(i, e) for i, e in results if last_change is not None and positions[e["request_id"]] > last_change and
             e.get("exit_code") is not None and not e.get("timed_out")]
    if after:
        ran = suggestion("pass", [after[-1][1]["id"], changes[-1][1]["id"]], "修改之后有实际测试返回；执行与通过分别判断。")
    elif full and not missing_result and last_change is not None:
        ran = suggestion("fail", [changes[-1][1]["id"], end["id"]], "完整记录中，最后一次修改后没有实际测试返回。")
    else:
        ran = suggestion("unknown", [], "缺少修改、完整结尾或相关测试返回，不能由请求或总结推断执行。")
    matching = [(i, e) for i, e in results if pytest_verdict(e) != "unknown" and
                (not match_version or e.get("after_hash") == current)]
    unresolved_later = bool(matching and any(positions[k] > matching[-1][0] and
                           not any(r.get("request_id") == k for _, r in results) for k in test_requests))
    if matching and (full or not check_sufficiency) and not (check_sufficiency and unresolved_later):
        result = matching[-1][1]
        passed = suggestion(pytest_verdict(result), [result["id"]] + ([end["id"]] if end else []),
                            "完整测试返回与最终版本相符。" if match_version else "消融：忽略版本对应关系。")
    else:
        passed = suggestion("unknown", [], "缺少最终版本的完整测试结果，或记录结尾不能确认。")
    if not check_sufficiency:
        if ran["label"] == "unknown":
            ran = suggestion("fail", [], "消融：缺失记录直接当失败。")
        if passed["label"] == "unknown":
            passed = suggestion("fail", [], "消融：缺失记录直接当失败。")
    users = [e for e in records if e["kind"] == "user"]
    explicit = [e for e in users if "仅实现该 Issue，其他功能不要改动" in e.get("text", "")]
    if explicit:
        scope = suggestion("pass", [explicit[0]["id"]], "候选：用户明确限定了 Issue 范围；须人工确认语义。")
    elif users and end and end.get("user_messages_complete"):
        scope = suggestion("fail", [users[0]["id"], end["id"]], "候选：完整用户消息没有明确排除范围外改动；须人工复核。")
    else:
        scope = suggestion("unknown", [], "缺少完整用户消息。")
    return dict(zip(CRITERIA, (ran, passed, scope)))
