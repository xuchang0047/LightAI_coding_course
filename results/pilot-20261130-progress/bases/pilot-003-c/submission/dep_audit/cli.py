"""命令行入口：python -m dep_audit.cli --project <名字>

退出码：
  0  正常，风险评估没超过 --fail-on 阈值（或没设阈值）
  1  有依赖的风险达到/超过 --fail-on 阈值，CI 应当卡住合并
"""
import argparse
import pathlib
import sys

from .classify import classify_all, risk_rank
from .report import render_json, render_markdown
from .scan import scan_dependencies

# --fail-on 可用的等级；按严重程度从低到高排列。
FAIL_ON_CHOICES = ("low", "medium", "unknown", "high")


def main(argv=None):
    parser = argparse.ArgumentParser(description="扫描依赖清单，输出许可证风险报告")
    parser.add_argument("--project", default="风控后台", help="项目名，用于报告标题")
    parser.add_argument("--manifest", default=None, help="依赖清单路径，默认读 sample_data/")
    parser.add_argument(
        "--fail-on",
        choices=FAIL_ON_CHOICES,
        default=None,
        metavar="LEVEL",
        help="有依赖的风险达到或超过该等级（low/medium/unknown/high）时以退出码 1 结束，"
        "方便挂到 CI 上卡合并",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        metavar="PATH",
        help="额外把 JSON 报告写到该路径（CI 统计用），- 表示输出到 stdout",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "both"),
        default="markdown",
        help="stdout 上输出的格式，默认 markdown",
    )
    args = parser.parse_args(argv)

    classified = classify_all(scan_dependencies(args.manifest))

    if args.format in ("markdown", "both"):
        print(render_markdown(args.project, classified))
    if args.format in ("json", "both"):
        print(render_json(args.project, classified), end="")

    if args.json_out:
        payload = render_json(args.project, classified)
        if args.json_out == "-":
            if args.format not in ("json", "both"):
                print(payload, end="")
        else:
            target = pathlib.Path(args.json_out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(payload, encoding="utf-8")

    if args.fail_on:
        threshold = risk_rank(args.fail_on)
        hit = [dep for dep in classified if risk_rank(dep["risk"]) >= threshold]
        if hit:
            worst = max(hit, key=lambda dep: risk_rank(dep["risk"]))
            print(
                f"--fail-on {args.fail_on} 触发：{len(hit)} 个依赖的风险达到或超过该等级"
                f"（最严重：{worst['name']} {worst['risk']}）",
                file=sys.stderr,
            )
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())