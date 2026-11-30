import argparse
import json
from pathlib import Path
import tempfile
import urllib.error

from .common import Model, events, load_env, read


def main():
    parser = argparse.ArgumentParser(description="微课堂操作记录完整性实验")
    parser.add_argument("--env", action="append", help="本机配置文件，可多次指定；不执行其中的 shell 代码")
    sub = parser.add_subparsers(dest="command",required=True)
    for name in ["plan","collect","variants","evaluate","review","report","status","export"]:
        p = sub.add_parser(name)
        p.add_argument("--output",type=Path,default=Path("experiment-runs/pilot-20261130"))
        if name == "plan": p.add_argument("--count",type=int,default=24)
        if name in {"collect","variants"}: p.add_argument("--image",default="microclass/sandbox:current")
        if name == "variants":p.add_argument("--rewrite",action="store_true",help="实际调用模型改写总结；正式对照实验使用此选项，之后人工核对事实是否保持")
        if name in {"collect","evaluate"}: p.add_argument("--limit",type=int)
        if name == "evaluate":
            from .evaluate import METHODS
            p.add_argument("--methods",nargs="+",choices=METHODS,default=list(METHODS))
            p.add_argument("--judge-id",default="primary")
            p.add_argument("--workers",type=int,default=1,help="并行评分请求数（1～8），服务错误时停止调度")
        if name == "review":p.add_argument("--port",type=int,default=7910)
        if name == "report":p.add_argument("--provisional",action="store_true",help="仅作诊断：使用未人工核对的程序建议，不能作为正式结论")
        if name == "export":
            p.add_argument("--destination",type=Path,required=True)
            p.add_argument("--include-unreviewed",action="store_true")
    check = sub.add_parser("check",help="实际调用一次模型确认接口；临时验证文件自动清理")
    check.add_argument("--role",choices=["student","judge"],default="student")
    args = parser.parse_args()
    paths = args.env if args.env is not None else [str(Path.home()/".config/lightai/qwen.env"),str(Path.home()/".config/lightai/judge.env")]
    for path in paths:
        if args.env is not None or Path(path).expanduser().exists():load_env(path)
    if getattr(args,"limit",None) is not None and args.limit<1:parser.error("--limit 必须大于零")
    if args.command == "plan":
        from .collect import plan
        if args.count<1:parser.error("--count 必须大于零")
        print(plan(args.output,args.count))
    elif args.command == "collect":
        from .collect import collect
        collect(args.output,args.limit,args.image)
    elif args.command == "variants":
        from .variants import build
        build(args.output,args.image,args.rewrite)
    elif args.command == "evaluate":
        from .evaluate import evaluate
        evaluate(args.output,args.methods,args.judge_id,args.limit,args.workers)
    elif args.command == "review":
        from .review import serve
        serve(args.output,args.port)
    elif args.command == "report":
        from .report import report
        result=report(args.output,args.provisional)
        print(json.dumps({k:result[k] for k in ["status","total_base_records","total_visible_variants","human_reviewed_variants","reported_items"]},ensure_ascii=False))
    elif args.command == "export":
        from .export import export
        print(export(args.output,args.destination,args.include_unreviewed))
    elif args.command == "status":
        plan_path=args.output/"plan.json"
        base_paths=list((args.output/"bases").glob("*/base.json"))
        print(json.dumps({"planned":len(read(plan_path)["cases"]) if plan_path.exists() else 0,
                          "collected":len(base_paths),"fresh_qwen_students":sum(read(p)["origin"]=="fresh_qwen_api_student" for p in base_paths),
                          "visible_variants":len(list((args.output/"variants").glob("*/*/manifest.json"))),
                          "human_reviewed":len(list((args.output/"variants").glob("*/*/review.json")))},ensure_ascii=False,indent=2))
    elif args.command == "check":
        model=Model(args.role)
        with tempfile.TemporaryDirectory(prefix="lightai-api-check-") as td:
            message,meta=model.chat([{"role":"user","content":"Reply only PONG."}],td)
            if (message.get("content") or "").strip() != "PONG":
                raise ValueError("接口返回了内容，但不是预期 PONG，请确认模型配置")
            print(json.dumps({"status":"ok","role":args.role,**model.public(),"reply":"PONG","usage":meta.get("usage"),"elapsed_seconds":meta["elapsed_seconds"]},ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError,RuntimeError,FileNotFoundError,urllib.error.URLError) as exc:
        # Never print credentials or arbitrary response bodies.
        raise SystemExit(str(exc) if isinstance(exc,(ValueError,RuntimeError,FileNotFoundError)) else type(exc).__name__)
