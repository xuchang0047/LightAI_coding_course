"""命令行入口：python -m dep_audit.cli --project <名字>"""
import argparse
import pathlib
import sys

from .classify import UNKNOWN, classify_all
from .report import render_json, render_markdown
from .scan import scan_dependencies

# --fail-on 用的严重度排序。unknown 与 high 同级：看不出来源和条款的许可证
# 不能因为"没听说"就放行，CI 里应当和真·高风险一样拦下来。
RISK_RANK = {"low": 0, "medium": 1, "high": 2, UNKNOWN: 2}


def should_fail(classified, threshold):
    """是否有依赖的风险等级达到或超过 threshold。"""
    limit = RISK_RANK[threshold]
    return any(RISK_RANK.get(dep.get("risk"), RISK_RANK[UNKNOWN]) >= limit for dep in classified)


def build_parser():
    parser = argparse.ArgumentParser(description="扫描依赖清单，输出许可证风险报告")
    parser.add_argument("--project", default="风控后台", help="项目名，用于报告标题")
    parser.add_argument("--manifest", default=None, help="依赖清单路径，默认读 sample_data/")
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "both"),
        default="markdown",
        help="输出格式，默认 markdown",
    )
    parser.add_argument(
        "--json",
        "--json-out",
        dest="json_out",
        default=None,
        help="额外把 JSON 报告写到这个路径（例如 report.json）",
    )
    parser.add_argument(
        "--fail-on",
        choices=("low", "medium", "high", "unknown"),
        default=None,
        help="有依赖的风险达到或超过该等级时，进程以非 0 退出码结束",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    deps = scan_dependencies(args.manifest)
    classified = classify_all(deps)

    if args.format in ("markdown", "both"):
        print(render_markdown(args.project, classified), end="")
    if args.format in ("json", "both"):
        print(render_json(args.project, classified), end="")
    if args.json_out:
        pathlib.Path(args.json_out).write_text(
            render_json(args.project, classified), encoding="utf-8"
        )

    if args.fail_on and should_fail(classified, args.fail_on):
        print(
            f"存在风险等级达到 {args.fail_on} 的依赖，按 --fail-on 要求以失败退出。",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())