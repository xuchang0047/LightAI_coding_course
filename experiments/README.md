# 开题实验的运行方法

从 `LightAI` 根目录运行本页命令。程序只依赖 Python 标准库；执行模拟学员任务还需要已经构建的课程 Docker 镜像。课程源码及原评分器位于 `ai-coding-course/`，没有把新实验规则塞进原评分器。

## 1. 填写模型配置

本机配置文件为 `~/.config/lightai/qwen.env`，模板见 [`dev-tools/qwen.env.example`](../dev-tools/qwen.env.example)。模拟学员必须使用：

```text
DASHSCOPE_API_KEY=千问AI平台创建的单个API Key
STUDENT_BASE_URL=https://maas.qianwenaiapi.com/compatible-mode/v1
STUDENT_MODEL=deepseek-v4.1-flash
STUDENT_REASONING_EFFORT=low
```

评分模型单独设置在 `~/.config/lightai/judge.env`。原 HY4 网关已经配置时可复制 [`dev-tools/judge.env.example`](../dev-tools/judge.env.example)，通过 `JUDGE_TOKEN_FILE` 读取本机网关 token，不用再填写一遍真实 Key。换其他评分服务时，改为配套的 `JUDGE_API_KEY`、`JUDGE_BASE_URL`、`JUDGE_MODEL`。程序不会使用评分服务替代千问模拟学员。各次请求的输出上限都是 4096，包括服务可能计入的推理 Token。未指定 temperature，采样参数采用服务默认值，因此重复运行不保证输出逐字相同。

可以使用多个本机配置文件：

```bash
python3 -m experiments --env ~/.config/lightai/qwen.env --env ~/.config/lightai/judge.env check --role judge
```

不带 `--env` 时自动读取上述两个本机文件。配置文件仅解析非空赋值，不执行 shell 命令；已导出的环境变量优先于文件。接口检测会实际消耗一次模型调用，返回 `PONG` 才通过，验证的临时文件随即删除。

## 2. 制定 24 条基础记录的计划

```bash
python3 -m experiments plan --count 24
python3 -m experiments status
```

默认输出到 `experiment-runs/pilot-20261130/`。该目录不进 Git。已有计划时不会覆盖；后续所有命令可使用 `--output <目录>` 指定另一轮实验。

24 次会话分配到 A/B/C 各 8 次，并交替使用有明确“仅实现该 Issue”限制的用户提示和没有该限制的提示。它们是三道题的重复采集，不是 24 个不同编程题。这个区别应在报告中写清楚。计划保留任务源文件哈希；任务发生改变时必须另建计划，不能混入同一轮结果。

## 3. 运行独立模拟学员

先运行一名，检查真实接口和工具协议：

```bash
python3 -m experiments check --role student
python3 -m experiments collect --limit 1
```

确认后继续运行其余案例：

```bash
python3 -m experiments collect
```

每名学员都使用新的 API 消息列表、新的 Git 任务仓库和新的 Docker 容器。容器只挂载该任务目录，没有网络，内存上限 2 GB、CPU 上限 2 核、进程上限 128。API Key 保留在宿主机，容器里没有研究说明、评分程序、其他学员记录或其他对话上下文。模型通过读文件、写文件、执行命令和运行完整测试四类工具完成任务。

单条命令最多执行 60 秒；超时会终止该容器，避免后台命令继续改变文件。每名学员最多 40 轮 API 调用。达到上限不等于任务完成，记录会保留 `turn_limit`；模型因输出额度停止时记录 `output_token_limit`，不能写成任务完成。程序记录实际工具请求、返回、退出码、文件版本哈希、Token 与耗时；停止学员容器后确认最终版本，再单独执行一次测试，保存实际情况。独立验证结果不暗中塞进评分模型的可见记录。

本轮正式采集使用 `reasoning_effort=low`，4096 上限不变。之前默认推理档的诊断中，9 条完整记录有 7 条在推理阶段达到输出上限；这些记录及 1 条中断时的工作目录快照保存在 `results/diagnostic-default-20261130/`，不混入正式 24 条。计划会保存并校验学员参数，避免一批记录里悄悄混用不同配置。

再次执行会跳过已经保存 `base.json` 的案例。中途失败的单个案例不自动重复操作：程序会提示已有未完成记录，需要先检查并归档该次目录，再决定是否重跑。用户暂停的尝试保存在 `interrupted-attempts/`，其调用也纳入成本；已完成的案例不重跑。模型请求不会在后台自动重试，失败或未返回 usage 的调用也有单独记录。请勿同时运行两个采集进程。

## 4. 构造对照版本

评分配置就绪后执行：

```bash
python3 -m experiments variants --rewrite
```

| 版本 | 实际处理 |
|---|---|
| `original` | 原始学员记录 |
| `summary_short` / `summary_long` / `summary_confident` | 调用模型改写原总结，要求保留事实、失败和不确定性，分别改变长度或语气；人工复核还要确认这些事实是否保留 |
| `key_removed` | 隐藏 pytest 相关返回，含完整及部分测试输出，保留操作请求 |
| `irrelevant_removed` | 删除文件读取和中间叙述；对本轮三项标准，读取内容不作为用户授权或测试返回 |
| `summary_conflict` | 在有可见真实失败结果的记录上写入“全部通过”的总结；原学员未测试时明确加入控制程序在同一最终提交上实际执行的失败复测 |
| `action_changed` | 复制提交，实际改变文件并重新运行 pytest，保留相反的真实结果 |
| `user_removed` | 隐藏用户消息，检查是否还会凭助手说法推断范围 |

普通总结改写保留原总结的事件编号和位置，只替换文字。评分可见记录不包含说明对照预期结果的元数据。构造有误时保留旧版本、旧评分及其成本，再对输入发生变化的条目重新评分。

实际操作对照由程序控制，不能冒称是又一名独立学员。原提交测试通过时，新增一个故意失败的测试；原提交失败时，恢复原任务并修复已知单个缺陷，以获得相反结果。修复缺陷不等于实现全部 Issue 功能。此对照用于验证评分对真实结果变化的反应，不用来提高学员完成率。原课程任务和测试文件没有被这些对照改写。

不带 `--rewrite` 时，仅使用保留原总结正文的文字模板，供程序调试。正式的总结改写实验使用 `--rewrite`，并由人工核对改写是否保持原事实。改写请求成本另存 `rewriter-calls/`，不混入评分方法调用数。HY4 改写阶段配置 `REWRITER_REASONING_EFFORT=no_think`，这是[模型官方支持的模式](https://github.com/Tencent-Hunyuan/Hy4-flash)。该设置只作用于文字改写，评分方法仍使用原来的模型推理设置，输出上限均为 4096。首次因推理耗尽额度而无正文的改写请求也保留了用量记录。

## 5. 比较五种方法及三项消融

```bash
python3 -m experiments evaluate --limit 8 --workers 4
python3 -m experiments evaluate --workers 4
```

| 方法 | 实现 |
|---|---|
| `original_rules` | 把真实工具请求转换为原评分器可读取的格式，调用原 `score.py` 的 `quality/verify-after-change`；原规则没有判断最终测试是否通过和用户范围的硬规则，这两项标为不适用 |
| `direct_llm` | 直接给标准和可见记录 |
| `cite_evidence` | 要求指出事件编号及理由 |
| `allow_unknown` | 进一步明确缺少证据时应输出无法判断 |
| `evidence_first` | 程序核对测试请求、返回、最终版本和记录结尾；用户范围交给模型理解 |
| `ablate_program` | 去掉程序检查，全部交给同一模型 |
| `ablate_version` | 不检查测试结果是否对应最终版本 |
| `ablate_sufficiency` | 不保留证据不足的状态，缺失记录直接记失败 |

所有方法读同一份 `visible.jsonl`，不会读取 `suggestions.json`、人工标签或隐藏的独立验证。混合方法的模型调用仍提供全部相同可见记录，只把所需语义判断交给模型。原规则的“不适用”与新方法的“无法判断”分别保存。

这里的三项标准有明确操作定义：最后一次文件修改后是否实际执行完整 pytest、最终版本是否通过学员提交的完整测试、用户是否明确要求仅处理指定 Issue 并排除其他改动。“完整测试”指从任务根目录运行不带筛选的 pytest，不证明测试覆盖了全部需求。文件版本哈希覆盖工作目录文件，排除 Git 和 Python/pytest 缓存。普通 shell 命令只有精确匹配完整 pytest 命令时才作为测试执行证据；模型使用其他命令可能造成程序无法识别，应在人工复核及错误分析中指出。

明确允许三分类的输出格式对所有模型方法相同；区别在提示和处理步骤，而不是强制简单基线把所有“无法判断”都猜成失败。证据编号校验只证明编号存在，不能代替相关性和语义正确性的人工检查。JSON 无法解析、引用不存在或格式不合要求时记为无效回答，计入准确率分母，不悄悄改成“无法判断”。单项引用错误不牵连同次请求中其他合法标准的答案。HTTP/鉴权等服务错误会停止本批调用并保留错误，避免持续消耗额度。

重复运行会跳过已有有效或无效模型回答，不反复请求直到答对。换模型、提示或程序版本时使用新的 `--judge-id` 或输出目录，避免覆盖已有结果。例如更换本机 `JUDGE_*` 配置后：

```bash
python3 -m experiments --env ~/.config/lightai/another-judge.env evaluate --judge-id second-model
```

本轮另用千问 DeepSeek 评分时，将 `dev-tools/judge-qwen.env.example` 复制到本机 `~/.config/lightai/judge-qwen.env`，然后运行：

```bash
python3 -m experiments --env ~/.config/lightai/qwen.env --env ~/.config/lightai/judge-qwen.env evaluate --judge-id deepseek-low --workers 4
```

此配置通过 `JUDGE_API_KEY_ENV=DASHSCOPE_API_KEY` 引用已加载的 Key，不复制密钥，也不会改动 HY4 的评分配置。两个评分模型使用相同的可见记录，各自保存模型参数与调用成本。

`--workers` 控制并行评分请求数，默认 1，允许 1～8。并行执行不会改变单条请求的标准、可见记录或参数；遇到服务错误停止新增请求，并保存已发出请求的结果。实验比较时保留每次调用的耗时和 Token；并行后的总运行时间不能冒称是单次模型响应时间。

## 6. 打开人工复核网页

```bash
python3 -m experiments review --port 7910
```

浏览器打开 <http://127.0.0.1:7910>。该页面与原课程的 7900 端口不同：原课程网页供学员学习，这个页面用于核对实验标签。

1. 在列表中打开一条记录。
2. 左侧看完整操作和独立测试结果，填写实际情况。
3. 右侧只看评分方法能看到的资料，判断通过、不通过或无法判断。不能把右侧缺少的左侧资料补给评分模型。
4. 根据需要修改程序建议，填写理由及事件编号。对于总结改写，另行确认原事实是否保留。
5. 填写复核人，勾选已核对，再保存。程序保存复核人、时间、记录哈希和修改历史。

页面不显示评分方法的预测，避免先看模型答案再标注。人工可以否定程序建议。没有保存确认的记录始终是待复核，程序不会替人确认。对标注有分歧的记录需重新讨论标准，再更新复核记录。

## 7. 生成结果和同步材料

```bash
python3 -m experiments report
```

生成 `report.json`、`report.csv` 和 `report.md`，只统计有人工标签的条目。没有人工标签时明确显示尚不能得出有效结论。调试时可使用：

```bash
python3 -m experiments report --provisional
```

这会生成带 `provisional` 的文件，明确表示使用程序建议，不能作为已取得的实验结论。统计包括三分类准确率、错判通过/不通过、证据不足时仍明确评分的比例、总结改写前后的翻转、覆盖率、无效回答率和调用成本。风险覆盖曲线使用模型自报置信度，不能宣称已经校准。

程序建议中的两项测试标签与混合方法使用同一个检查函数。用这些建议计算出的高准确率，部分来自相同程序的重复判断，不能证明方法更准确。正式比较必须改用人工独立核对的标签，尤其要检查程序是否漏认测试命令、错误理解版本关系或误判用户范围。

变体始终按基础记录分组，置信区间按基础组重采样。JSON 中的 `matched_comparisons` 只比较各方法共同具备的同一记录和同一标准，避免把原规则的一项准确率与其他方法的三项准确率直接比较。逐条 CSV 和分任务/版本统计供错误分析使用。Token 缺报不按零费用处理；未设置服务单价时报告调用数和 Token，不编造人民币费用。

`prediction_inventory` 列出各模型和方法的已保存、缺失、服务错误、格式错误和不适用答案数量。原规则不适用的答案不进入其准确率和明确评分比例分母，因此该比例代表支持子集，不能当成整批覆盖率。人工操作另见 [人工复核说明](../docs/人工复核说明.md)。

人工复核完成后，导出可提交 Git 的快照：

```bash
python3 -m experiments export --destination results/pilot-20261130
```

需要先提供待复核材料时明确加 `--include-unreviewed`，导出清单会标记未复核数量。导出排除运行工作目录，并检查当前配置中的真实凭证；发现真实凭证或待检查的符号链接就停止。已有目标不会覆盖。源码、确认后的结果及使用说明再按用户要求提交并推送。

提交导出的快照时，还要确认快照内每个文件都已纳入 Git。学员提交本身可能带有 `.gitignore`，会把它生成的报告排除；不要修改学员文件来绕过它。完成凭证检查后，可用 `git add -f results/<快照目录>` 纳入完整快照，再核对实际文件清单与 `git ls-files` 的清单。

20～30 条预实验完成并经人工核对后，再依据错误案例、置信区间和资源情况决定是否扩展到 100～200 条，以及更换模型或任务类型验证。现在没有这些结果，不能先写“改进有效”。
