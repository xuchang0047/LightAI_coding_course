"""命令行入口：python -m dep_audit.cli --project <名字>

退出码：
  0  没超过 --fail-on 阈值（或没给 --fail-on）
  1  有依赖达到了 --fail-on 阈值
"""
import argparse
import pathlib
import sys

from .classify import THRESHOLD_LEVELS, classify_all, violations
from .report import render_json, render_markdown
from .scan import scan_dependencies

DEFAULT_JSON_OUT = "audit-report.json"


def build_parser():
    parser = argparse.ArgumentParser(description="扫描依赖清单，输出许可证风险报告")
    parser.add_argument("--project", default="风控后台", help="项目名，用于报告标题")
    parser.add_argument("--manifest", default=None, help="依赖清单路径，默认读 sample_data/")
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "both"),
        default="markdown",
        help="报告输出格式（默认 markdown；both = 屏幕出 Markdown + 同时写 JSON）",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help=(
            "JSON 报告落盘路径：--format json 时默认 '-'（stdout），"
            f"--format both 时默认 {DEFAULT_JSON_OUT}"
        ),
    )
    parser.add_argument(
        "--fail-on",
        choices=THRESHOLD_LEVELS,
        default=None,
        help="任一依赖的风险达到或超过该等级时以退出码 1 结束（unknown 按 high 计），便于挂 CI",
    )
    return parser


def _write_json(project, classified, target):
    text = render_json(project, classified)
    if target == "-":
        print(text, end="")
        return
    pathlib.Path(target).write_text(text, encoding="utf-8")
    print(f"JSON 报告已写入：{target}", file=sys.stderr)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.json_out and args.format == "markdown":
        parser.error("--json-out 需要配合 --format json 或 --format both 使用")

    deps = scan_dependencies(args.manifest)
    classified = classify_all(deps)

    if args.format in ("markdown", "both"):
        print(render_markdown(args.project, classified))
    if args.format == "json":
        # 纯 JSON 输出默认走 stdout，方便 CI 直接管道解析。
        _write_json(args.project, classified, args.json_out or "-")
    elif args.format == "both":
        _write_json(args.project, classified, args.json_out or DEFAULT_JSON_OUT)

    if args.fail_on:
        hits = violations(classified, args.fail_on)
        if hits:
            print(
                f"--fail-on {args.fail_on}：{len(hits)} 个依赖达到阈值"
                f"（{', '.join(dep['name'] for dep in hits)}）",
                file=sys.stderr,
            )
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())