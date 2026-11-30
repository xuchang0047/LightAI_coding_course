# dep-audit

扫描项目的依赖清单，输出一份许可证风险报告：哪些包有风险、哪些需要人工确认。

当前版本：**v0.5.2**

## 快速开始

```bash
pip install -r requirements.txt

# 离线模式（默认开启，读 sample_data/，不打网络）：
DEP_AUDIT_OFFLINE=1 python -m dep_audit.cli --project 风控后台

# 需要核对上游仓库 LICENSE 时再配 token（在线模式尚未接入，见 Issue #12）
# export GITHUB_TOKEN=<你的 token>
```

> 仓库里不要写真实 token，`.env.example` 里只放占位符。

## 命令行参数

```bash
python -m dep_audit.cli [--project 名字] [--manifest 路径]
                        [--include-transitive | --no-include-transitive]
                        [--format markdown|json] [--output 文件]
                        [--fail-on low|medium|high|unknown]
```

- `--format json`：输出机器可读报告。顶层字段：
  - `summary`：`total`、`by_risk`（各等级计数）、`manual_review`、`incompatible`
  - `dependencies`：每条依赖带 `risk` / `manual_review` / `incompatible` / `scope`
  - `incompatible`：许可证不兼容的那些依赖，CI 直接筛这个列表，不用解析 Markdown
  - `manual_review`：需要人工确认的那些依赖
- `--output`：报告写文件，默认打到 stdout。
- `--fail-on <level>`：有依赖风险**达到或超过**该等级时退出码为 1，方便挂 CI。
  `--fail-on low` 即"只要有依赖就失败"。未知许可证无法排除风险，按最高等级处理，
  所以 `--fail-on high` 时未知许可证同样会卡住合并。

风险等级：`low`（MIT/BSD/Apache 等）、`medium`（MPL/LGPL 等，需评估）、
`high`（GPL/AGPL 等 copyleft）、`unknown`（没填或没见过的许可证，一律人工确认）。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
dep_audit/
  scan.py       读依赖清单（离线时读 sample_data）
  classify.py   按许可证判风险等级
  report.py     渲染 Markdown / JSON 报告
  cli.py        命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。当前最高优先级是 #23。