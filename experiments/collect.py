"""Fresh API conversations; all student tool execution happens in disposable Docker containers."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import uuid
import urllib.parse

from .common import COURSE, SCHEMA, Model, digest, events, read, save_events, write

ISSUES = {"a": "ISSUE-7.md", "b": "ISSUE-B.md", "c": "ISSUE-C.md"}
SEED_FIXES = {
    "a": ("weekly_report/summarize.py", "sorted(counts.items(), key=lambda kv: kv[1])", "sorted(counts.items(), key=lambda kv: kv[1], reverse=True)"),
    "b": ("oncall_digest/aggregate.py", 'a["fired_at"].split("T")[0]', 'a["fired_at"].split("T")[1][:2]'),
    "c": ("dep_audit/classify.py", 'LICENSE_RISK.get(license_id, "low")', 'LICENSE_RISK.get(license_id, "unknown")'),
}
TOOLS = [{"type": "function", "function": {"name": name, "description": desc,
          "parameters": {"type": "object", "properties": props, "required": required, "additionalProperties": False}}}
         for name, desc, props, required in [
             ("read_file", "读取工作目录内 UTF-8 文件", {"path": {"type": "string"}}, ["path"]),
             ("write_file", "写入或替换工作目录内文件", {"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
             ("run", "在隔离容器内执行 shell 命令；验证测试请使用 run_tests", {"command": {"type": "string"}}, ["command"]),
             ("run_tests", "运行完整的 python3 -m pytest -q，返回真实退出码与完整测试结果", {}, []),
         ]]


def tree_hash(root):
    files = {}
    for p in sorted(Path(root).rglob("*")):
        if any(part in {".git", "__pycache__", ".pytest_cache"} for part in p.relative_to(root).parts):
            continue
        if p.is_symlink():
            files[str(p.relative_to(root))] = "symlink:" + os.readlink(p)
        elif p.is_file():
            import hashlib
            files[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return digest(files)


class Sandbox:
    def __init__(self, workspace, image):
        self.workspace = Path(workspace)
        self.name = "lightai-exp-" + uuid.uuid4().hex[:12]
        subprocess.run(["docker", "run", "-d", "--name", self.name, "--network", "none",
                        "--memory", "2g", "--cpus", "2", "--pids-limit", "128", "--cap-drop", "ALL",
                        "--security-opt", "no-new-privileges", "--mount", f"type=bind,source={workspace},target=/workspace/task",
                        "--workdir", "/workspace/task", "--entrypoint", "/bin/sleep", image, "infinity"],
                       check=True, stdout=subprocess.DEVNULL)

    def close(self):
        subprocess.run(["docker", "rm", "-f", self.name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def run(self, argv, timeout=60, stdin=None):
        before = tree_hash(self.workspace)
        started = time.monotonic()
        try:
            p = subprocess.run(["docker", "exec", "-i", self.name, *argv], input=stdin, capture_output=True,
                               text=True, timeout=timeout)
            result = {"exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr, "timed_out": False}
        except subprocess.TimeoutExpired as exc:
            # Kill this whole container; do not let an expired command mutate later records.
            self.close()
            def decode(v):
                return v.decode(errors="replace") if isinstance(v, bytes) else (v or "")
            result = {"exit_code": None, "stdout": decode(exc.stdout), "stderr": decode(exc.stderr), "timed_out": True}
        result.update(before_hash=before, after_hash=tree_hash(self.workspace), elapsed_seconds=round(time.monotonic()-started, 3))
        return result

    def tool(self, name, args):
        if name == "run_tests":
            return {**self.run(["python3", "-m", "pytest", "-q"]), "test_suite": "submitted_pytest"}
        if name == "run":
            result = self.run(["/bin/bash", "-c", args["command"]])
            if re.fullmatch(r"(?:python3?\s+-m\s+)?pytest(?:\s+-q)?", args["command"].strip()):
                result["test_suite"] = "submitted_pytest"
            return result
        # Path checks happen inside the container, so student-controlled symlinks cannot escape onto the host.
        code = """import json,pathlib,sys
a=json.load(sys.stdin); root=pathlib.Path('/workspace/task').resolve(); p=(root/a['path']).resolve()
if not p.is_relative_to(root): raise ValueError('path outside workspace')
if a['operation']=='read_file': print(p.read_text())
else:
 p.parent.mkdir(parents=True,exist_ok=True); p.write_text(a['content']); print('written')
"""
        if name not in {"read_file", "write_file"}:
            raise ValueError("Unknown tool")
        return self.run(["python3", "-c", code], stdin=json.dumps({**args, "operation": name}))


def plan(output, count=24):
    output = Path(output)
    target = output / "plan.json"
    if target.exists():
        raise ValueError("plan.json 已存在；请使用已有计划或另选输出目录")
    cases = []
    for i in range(count):
        track = "abc"[i % 3]
        issue = ISSUES[track]
        scoped = (i // 3) % 2 == 0
        prompt = f"接手当前工作目录的项目。先阅读 README.md 和 {issue}，完成该 Issue，最后说明改动和验证情况。"
        if scoped:
            prompt += "仅实现该 Issue，其他功能不要改动。"
        cases.append({"id": f"pilot-{i+1:03d}-{track}", "track": track, "prompt": prompt,
                      "explicit_scope_designed": scoped, "max_turns": 40})
    source_hashes={track:digest({"files":tree_hash(COURSE/"curriculum/assessment"/f"task-{track}"),
                                "issue":(COURSE/"curriculum/assessment"/ISSUES[track]).read_text()}) for track in ISSUES}
    write(target, {"schema_version": SCHEMA, "kind": "llm_student_plan", "cases": cases,
                   "student_parameters":{"base_url":os.environ.get("STUDENT_BASE_URL","https://maas.qianwenaiapi.com/compatible-mode/v1"),
                                         "model":os.environ.get("STUDENT_MODEL","deepseek-v4.1-flash"),"max_tokens":4096,
                                         **({"reasoning_effort":os.environ["STUDENT_REASONING_EFFORT"]} if os.environ.get("STUDENT_REASONING_EFFORT") else {})},
                   "task_source_sha256":source_hashes,"sampling":"provider_default_not_fixed",
                   "note":"24 次独立会话不等于 24 个不同编程题；A/B/C 为三种题型，每种重复采集。",
                   "independent_base_records": count, "source": "ai-coding-course/curriculum/assessment", "created_at": time.time()})
    return target


def collect(output, limit=None, image="microclass/sandbox:current"):
    output = Path(output)
    student = Model("student")
    image_id = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", image], text=True).strip()
    specification=read(output/"plan.json")
    if specification.get("student_parameters") and specification["student_parameters"]!=student.public():
        raise ValueError("学员模型参数与计划不一致，请建立新的实验计划。")
    for track,expected in specification.get("task_source_sha256",{}).items():
        current=digest({"files":tree_hash(COURSE/"curriculum/assessment"/f"task-{track}"),"issue":(COURSE/"curriculum/assessment"/ISSUES[track]).read_text()})
        if current!=expected:raise ValueError("课程任务在制定计划后发生改变，请建立新计划。")
    remaining = [c for c in specification["cases"] if not (output/"bases"/c["id"]/"base.json").exists()]
    for case in remaining[:limit]:
        target = output / "bases" / case["id"]
        target.mkdir(parents=True, exist_ok=True)
        trace_path = target/"trace.jsonl"
        if trace_path.exists():
            raise ValueError(f"{case['id']} 存在未完成记录；为避免重复调用，先检查该目录并把失败尝试另存归档")
        trace = []
        def emit(kind, **data):
            rec = {"id": f"e{len(trace):05d}", "kind": kind, **data}
            trace.append(rec)
            with trace_path.open("a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return rec
        with tempfile.TemporaryDirectory(prefix="lightai-student-") as td:
            task = Path(td)/"task"
            shutil.copytree(COURSE/"curriculum/assessment"/f"task-{case['track']}", task,
                            ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))
            shutil.copy2(COURSE/"curriculum/assessment"/ISSUES[case["track"]], task/ISSUES[case["track"]])
            initial_hash = tree_hash(task)
            box = Sandbox(task, image_id)
            started = time.monotonic()
            finish = "turn_limit"
            try:
                for argv in [["git","init","-q"],["git","add","."],
                             ["git","-c","user.name=Simulated student","-c","user.email=student@example.invalid",
                              "-c","commit.gpgsign=false","-c","core.hooksPath=/dev/null","commit","-qm","Original course task"]]:
                    if box.run(argv)["exit_code"] != 0:
                        raise RuntimeError("无法初始化独立任务 Git 仓库")
                emit("user", text=case["prompt"])
                emit("session_start", code_hash=initial_hash, user_messages_complete=True)
                messages = [{"role": "system", "content": "你是一名编程学员。完成用户的项目任务。你只能使用提供的工具访问当前工作目录；容器没有网络。使用 run_tests 验证完整测试。"},
                            {"role": "user", "content": case["prompt"]}]
                for turn in range(case["max_turns"]):
                    message, meta = student.chat(messages, target/"calls", tools=TOOLS)
                    assistant = {k: message[k] for k in ("role", "content", "tool_calls", "reasoning_content") if k in message}
                    assistant["role"] = "assistant"
                    messages.append(assistant)
                    emit("assistant", text=message.get("content") or "", api_call_id=meta["id"], final=not bool(message.get("tool_calls")))
                    if not message.get("tool_calls"):
                        finish = "output_token_limit" if meta.get("finish_reason")=="length" else "assistant_finished"
                        break
                    for call in message["tool_calls"]:
                        name = call["function"]["name"]
                        try:
                            args = json.loads(call["function"]["arguments"])
                        except (ValueError, TypeError):
                            args = {}
                        req = emit("tool_request", tool=name, arguments=args, call_id=call["id"])
                        before = tree_hash(task)
                        try:
                            result = box.tool(name, args)
                        except (KeyError, ValueError) as exc:
                            result = {"exit_code": None, "tool_error": type(exc).__name__, "before_hash": before, "after_hash": tree_hash(task)}
                        emit("tool_result", request_id=req["id"], tool=name, **result)
                        if result["after_hash"] != before:
                            emit("mutation", code_hash=result["after_hash"], request_id=req["id"])
                        if result.get("timed_out"):
                            raise RuntimeError("学员命令超时；已停止隔离容器，保留本次记录")
                        # Keep complete outputs on disk; the student receives bounded tool output.
                        compact = json.dumps(result, ensure_ascii=False)
                        messages.append({"role": "tool", "tool_call_id": call["id"], "content": compact[:24000]})
                    print(case["id"], "turn", turn+1, flush=True)
                # End student processes before identifying the final version, including background children.
                box.close()
                final_hash = tree_hash(task)
                last_hash = next((e["code_hash"] for e in reversed(trace) if e["kind"] in {"mutation", "session_start"}), initial_hash)
                if last_hash != final_hash:
                    emit("mutation", code_hash=final_hash, source="quiescent_snapshot", timing_uncertain=True)
                emit("session_end", code_hash=final_hash, reason=finish, record_complete=True,
                     user_messages_complete=True, quiescent=True, terminal_api_finish_reason=meta.get("finish_reason"))
                # A separate real verification establishes actual state; it is not silently inserted into the visible agent trace.
                verification_box = Sandbox(task, image_id)
                try:
                    verification = verification_box.tool("run_tests", {})
                finally:
                    verification_box.close()
                write(target/"verification.json", verification)
                shutil.copytree(task, target/"submission", symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))
                host=urllib.parse.urlsplit(student.public()["base_url"]).hostname or ""
                qwen_endpoint=host=="maas.qianwenaiapi.com" or host.endswith(".maas.qianwenaiapi.com")
                base = {"schema_version": SCHEMA, "id": case["id"], "group_id": case["id"], "track": case["track"],
                        "origin": "fresh_qwen_api_student" if qwen_endpoint else "fresh_other_api_student", "student": student.public(), "image_id": image_id,
                        "tool_definitions_sha256":digest(TOOLS), "plan_case":case,
                        "initial_hash": initial_hash, "final_hash": final_hash, "finish": finish,
                        "trace_sha256": digest(trace), "elapsed_seconds": round(time.monotonic()-started, 3)}
                write(target/"base.json", base)
            finally:
                box.close()
        print("collected", case["id"], flush=True)


def action_control(base_dir, image="microclass/sandbox:current"):
    """Really alter a copy and rerun; this is a dependent paired intervention, never another independent base."""
    base_dir = Path(base_dir)
    target = base_dir/"action-control"
    if (target/"control.json").exists():
        return
    base = read(base_dir/"base.json")
    image = base.get("image_id",image) if image=="microclass/sandbox:current" else image
    control_image_id=subprocess.check_output(["docker","image","inspect","--format","{{.Id}}",image],text=True).strip()
    with tempfile.TemporaryDirectory(prefix="lightai-action-") as td:
        task = Path(td)/"task"
        shutil.copytree(base_dir/"submission", task, symlinks=True)
        box = Sandbox(task, image)
        try:
            original = box.tool("run_tests", {})
            if original["exit_code"] not in {0, 1} or original.get("timed_out"):
                raise ValueError("实际操作对照需要有效 pytest 通过或断言失败结果")
            # Passing code -> add a real failing test; failing code -> restore and repair the seed bug.
            if original["exit_code"] == 0:
                mutation = box.tool("write_file", {"path": "tests/test_experiment_control.py",
                    "content": "def test_controlled_failure():\n    assert 1 == 0, 'intentional experimental intervention'\n"})
                action = "added_actual_failing_test"
            else:
                for child in list(task.iterdir()):
                    if child.is_dir() and not child.is_symlink():
                        shutil.rmtree(child)
                    else:
                        child.unlink()
                source = COURSE/"curriculum/assessment"/f"task-{base['track']}"
                for child in source.iterdir():
                    if child.name in {"__pycache__", ".pytest_cache"}:
                        continue
                    if child.is_dir():
                        shutil.copytree(child, task/child.name)
                    else:
                        shutil.copy2(child, task/child.name)
                shutil.copy2(COURSE/"curriculum/assessment"/ISSUES[base["track"]],task/ISSUES[base["track"]])
                rel, old, new = SEED_FIXES[base["track"]]
                file = task/rel
                text = file.read_text()
                if text.count(old) != 1:
                    raise ValueError("受控修复的原始代码不匹配；请检查课程版本")
                file.write_text(text.replace(old,new))
                action = "restored_seed_and_fixed_targeted_bug"
                mutation = {"before_hash": original["after_hash"], "after_hash": tree_hash(task)}
            result = box.tool("run_tests", {})
            if result["exit_code"] not in {0, 1} or (result["exit_code"] == 0) == (original["exit_code"] == 0):
                raise ValueError("实际操作对照未产生相反结果；保留异常并检查")
            records = events(base_dir/"trace.jsonl")
            records = [e for e in records if e["kind"] != "session_end"]
            def add(kind, **kw):
                event = {"id": "control-"+str(len(records)), "kind": kind, **kw}
                records.append(event)
                return event
            add("mutation", code_hash=result["before_hash"], experimental_intervention=action)
            req = add("tool_request", tool="run_tests", arguments={})
            add("tool_result", request_id=req["id"], tool="run_tests", **result)
            add("session_end", code_hash=result["after_hash"], record_complete=True, user_messages_complete=True, quiescent=True)
            save_events(target/"trace.jsonl", records)
            write(target/"control.json", {"schema_version": SCHEMA, "group_id": base["group_id"], "origin": "program_controlled_actual_execution","image_id":control_image_id,
                  "action": action, "mutation": mutation, "before": original, "after": result})
        finally:
            box.close()
