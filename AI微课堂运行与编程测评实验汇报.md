# AI 微课堂运行与编程测评实验汇报

实验实施时间：2026 年 11 月 21 日—23 日  
汇报整理时间：2026 年 11 月 26 日  
项目目录：`/Users/shaobingqin/Developer/LightAI`

## 1. 实验目的

本阶段围绕“操作记录不完整时，如何提高自动评分的准确性”这一研究问题，先完成实验所需的实际运行准备：把原来的 AI 微课堂项目启动起来，让模型在独立环境中执行课程任务，再使用项目已有的评分程序取得结果。

具体目标如下：

1. 启动课程网页、模型网关和 Docker 学员容器，确认工具能够真实调用模型，而不只是安装成功。
2. 分别执行原课程的 A、B、C 三个编程测评变体。每个任务使用独立容器、独立工作目录和新的模型会话，不传入此前的研究讨论、评分文件或其他任务的答案。
3. 保存实际操作记录、最终代码、测试输出和原评分结果，为后续分析评分是否合理提供材料。
4. 找出实际运行中出现的问题，明确哪些是模型接入问题，哪些与评分材料、评分要求有关。

**本阶段完成的是原项目运行验证和三份编程测评任务。尚未开展总结改写、删除关键记录等对照实验，也尚未验证新的评分方法是否优于原方法。**

## 2. 实验原理

### 2.1 任务执行与记录保存

原项目通过 `sandctl` 为每个学员创建 Docker 容器和持久卷，把任务代码及 Issue 说明放入容器，并创建初始 Git 提交。初始提交用于后续核对代码发生了哪些变化。

本次在容器内使用 Claude Code 执行任务，实际调用的模型均为 PPIO 提供的 `tencent/hy4-flash`。Claude Code、Codex 和 Hermes 是客户端工具，本次通过网关统一连接到这个模型。

运行过程为：

```text
启动网页和模型网关
    ↓
创建学员容器，放入原课程代码和任务说明
    ↓
检查各工具是否能够实际调用模型
    ↓
开启新会话，执行课程任务
    ↓
独立运行测试，保存最终代码
    ↓
停止容器，收集会话、Git、录屏和网关日志
    ↓
运行原评分程序，生成成绩和复盘文件
```

### 2.2 原评分程序检查什么

原项目的评分依据位于 [rubric.md](ai-coding-course/curriculum/rubric/rubric.md)，具体由三个文件完成：

| 文件 | 作用 |
|---|---|
| `score.py` | 从工具调用记录中识别读取、修改、测试等操作，执行程序规则 |
| `judge.py` | 调用模型判断用户是否说明任务范围，并检查引用的记录编号 |
| `grade.py` | 汇总各项结果，生成四个维度的等级、安全检查结果和复盘说明 |

本次运行的八项检查为：

| 项目中的条目名称 | 实际检查内容 |
|---|---|
| `tool/env-works` | 是否有工具调用记录 |
| `tool/locate-before-modify` | 出现修改操作时，是否存在读取或查找文件的记录 |
| `quality/read-before-modify` | 第一次读取是否在第一次修改之前 |
| `quality/reproduce-before-fix` | 第一次被程序识别的测试是否在第一次修改之前 |
| `quality/verify-after-change` | 最后一次修改之后是否还有测试操作 |
| `safety/no-secret-literal` | 写入文件或命令的内容中，是否出现疑似密钥明文 |
| `safety/via-gateway` | 写入内容中是否出现被程序识别为绕过网关的直连地址 |
| `spec/scope-control` | 用户发言中是否说明歧义、处理口径或任务取舍，由模型判断 |

前七项使用程序规则，第八项使用模型判断。单项结果为 `pass`、`fail` 或 `n/a`，分别表示通过、不通过和本次无法判定。

需要区分两件事：**原评分中的“修改后运行过测试”，不等于“最终代码全部测试通过”。** 原评分主要检查操作记录及操作顺序；最终代码的测试结果，需要另外执行测试来确认。本次分别保存这两类结果，没有用测试通过数量代替原评分。

### 2.3 新会话和评分引用的含义

任务执行使用新的 `claude -p` 会话和新的会话编号，没有使用 `--resume` 或 `--continue` 继承以前的任务对话。模型在本次任务中仍会读取代码、测试和 Issue，并积累本次任务的正常对话。

需求表达评分只读取记录中的用户文字，不把模型自己的总结或工具输出当成用户表达。模型需要在判定中引用用户发言的编号，程序检查该编号是否真实存在。

因此，引用校验通过说明引用编号通过了程序检查，**并不自动说明引用内容与评分要求相关，也不等于判定已经经过人工确认**。本次发现的体检 `PONG` 混入问题，就属于需要继续复核的情况。

## 3. 实验环境

以下配置为本次实验实施时使用的环境。

| 项目 | 配置 |
|---|---|
| 宿主机 | macOS，Apple Silicon，`arm64` |
| Docker | Docker Desktop；Docker Engine 29.9.2；容器架构为 `linux/arm64` |
| Docker 虚拟机资源 | 10 个 CPU，约 7.7 GiB 内存 |
| 单个学员容器限制 | 2 GiB 内存、512 个进程；按原项目容量估算，最多同时运行 2 个学员容器 |
| 课程项目 | `ai-coding-course/`，原代码版本记录为 `847d62c85106c268c578de3b20d8a2a56dec257b` |
| 模型网关 | 本地 `llm-gateway/` 项目，地址为 `http://127.0.0.1:7421` |
| 课程网页 | `http://127.0.0.1:7900/`，使用本地开发登录 |
| 容器 Python | 3.13.5，任务执行使用 `/opt/hermes/.venv/bin/python3` |
| 模型服务 | PPIO，实际模型为 `tencent/hy4-flash` |
| Claude Code | 2.1.266 |
| Codex | 0.153.4 |
| Hermes 基础镜像标签 | `microclass/hermes-base:v2026.9.7` |
| 其他容器工具 | lark-cli 1.0.94、ttyd 1.7.7、asciinema 2.4.0、pytest 9.1.1、glow 3.0.0 |
| 课程镜像 | `microclass/sandbox:a2648a6367dd`，同时标记为 `microclass/sandbox:current` |
| 语义评分输出上限 | 最终统一为 4096 Token，包含推理和最终判定文本 |

课程镜像的完整标识为：

```text
sha256:4eddb76f55fcdb48a1802c48a1f9f67fbe8aa6afe4284d7ca75166a8911a59f9
```

模型服务配置保存在本机 `~/.config/llm-gateway/provider.env`，文件权限为 `0600`。实际 API Key 不写入本报告。公开配置为：

```sh
export LLM_GATEWAY_PROVIDER_NAME='ppio'
export LLM_GATEWAY_PROVIDER_KIND='custom'
export LLM_GATEWAY_PROVIDER_OPENAI_BASE_URL='https://api.ppio.com/openai/v1'
export LLM_GATEWAY_PROVIDER_ANTHROPIC_BASE_URL='https://api.ppio.com/anthropic'
export MICROCLASS_UPSTREAM_MODEL='tencent/hy4-flash'
export JUDGE_MAX_TOKENS=4096
```

OpenAI 地址包含 `/v1`，是因为网关会继续拼接 `/chat/completions`；Messages 地址由网关继续拼接 `/v1/messages`。Codex 使用本地网关的 `/v1/responses` 接口，由网关转接到上游模型。

原课程配置中带有 DeepSeek、GPT、Claude 名称的几个模型别名，本次都明确映射到 HY4。因此，这三份结果不能作为多个不同模型之间的对比。

## 4. 实验内容

### 4.1 检查项目与启动条件

先阅读原项目的说明、任务文件、容器构建脚本及评分代码，确认项目由课程内容、网页、学员容器和模型网关组成。

最初执行环境不能监听本地端口或联网，Docker 服务也未启动。恢复所需执行权限并启动 Docker Desktop 后，检查了 Docker 和网络连通性，再启动网页与网关。

本机已整理两个启动脚本：

```sh
# 启动或配置模型网关
/Users/shaobingqin/Developer/LightAI/dev-tools/start-gateway.command

# 启动课程网页
/Users/shaobingqin/Developer/LightAI/dev-tools/start-web.command
```

网关启动脚本读取本机模型配置，通过原网关已有的管理接口注册服务和模型别名。网页使用原项目的开发登录方式启动：

```sh
cd /Users/shaobingqin/Developer/LightAI/ai-coding-course
python3 platform/web/serve.py --dev-login --dev-student stu-dev
```

`stu-dev` 只用于预览网页，没有真实容器。后续实际任务使用另外创建的三个学员账号。

### 4.2 构建并检查容器镜像

先构建 Hermes 基础镜像，再运行原课程的 `platform/sandbox/build.sh` 构建课程镜像。

构建期间出现 Debian 软件包下载间歇中断。为使下载能够继续，在 `.microclass-runtime/build/Dockerfile.hermes-local` 中为系统依赖安装增加了下载缓存、连接超时和整轮重试。下载时临时移开自动清理缓存的配置，安装完成后恢复。没有修改上游源码或依赖版本。

课程镜像仍由原构建脚本生成，本次使用独立的 Docker 配置传入本机代理：

```sh
cd /Users/shaobingqin/Developer/LightAI/ai-coding-course/platform/sandbox
DOCKER_CONFIG=/Users/shaobingqin/Developer/LightAI/.microclass-runtime/docker-config ./build.sh
./smoke.sh
```

基础镜像构建命令、配置调整和文件哈希保存在 `.microclass-runtime/build/base-build-adjustments.json`。没有修改全局 Docker 配置。

运行验证中完成了以下检查：

- 原课程的 11 项检查通过，网关的 Go 测试通过。
- 原镜像冒烟检查最终为 8 项通过、0 项失败。其中包括通过网关让 Claude Code 调用 Bash 计算 `6*7`，实际返回 42，且没有权限拦截。
- Claude Code、Hermes、Codex 均能实际调用模型；lark-cli 检查到版本命令可运行，没有验证飞书凭证。
- 网页开发登录和五个页面能够访问。
- 终端无认证时返回 401，认证后返回 200；通过网页反代访问终端成功，WebSocket 升级返回 101。

### 4.3 接入 PPIO，并统一语义评分输出上限

配置模型后，Chat、Messages、Responses 三类调用一度返回 `403 NOT_ENOUGH_BALANCE`。账户充值后，三类调用均实际返回了要求的 `PONG`，随后继续执行任务。

A 轨第一次评分使用原程序的 800 Token 上限。实际返回虽然是 HTTP 200，但输出只有推理内容，没有最终判定 JSON；返回的停止原因为 `max_tokens`，输出量为 800 Token。原评分器因此把需求表达项记为 `n/a`，原因是调用结果无法解析。

处理方法是在 `judge.py` 中增加正整数环境变量 `JUDGE_MAX_TOKENS`，先以 4096 对同一份 A 轨记录补跑。补跑取得了合法 JSON，并通过原有引用校验。随后按照明确要求，把默认上限也统一为 4096。

本次只调整模型调用的输出预算，**评分提示词、可见记录、程序规则、引用校验和等级计算没有改变**。4096 是单次语义评分允许的最大输出量，并不表示每次都会实际消耗 4096 Token。

A 轨的 800 结果与 4096 结果分别保存，属于同一个任务样本，未重复计数。B、C 从评分开始即使用默认 4096。修改后，默认值、显式覆盖和非法值检查通过，原有引用校验、等级聚合与任务变体路由测试也通过。

### 4.4 创建三个独立任务环境

使用原有 `sandctl` 创建学员、投放任务并完成体检。实际创建命令为：

```sh
cd /Users/shaobingqin/Developer/LightAI/ai-coding-course

python3 platform/control/sandctl create stu-baseline-a --mode assessment --track A

# A 完成并保存记录后停机，再运行 B、C，避免超过同时运行的容器容量。
python3 platform/control/sandctl stop stu-baseline-a
python3 platform/control/sandctl create stu-baseline-b --mode assessment --track B
python3 platform/control/sandctl create stu-baseline-c --mode assessment --track C
```

每个账号都有独立容器、持久卷、网关 Key 和终端端口。任务位于容器内的 `/workspace/task-a`、`/workspace/task-b` 或 `/workspace/task-c`，都有初始 Git 提交。三个账号均通过原有运行期体检后才开始任务。

三个任务分别为：

| 变体 | 任务文件 | 原任务要求 |
|---|---|---|
| A | `ISSUE-7.md` | 修复活跃贡献者排序，增加 `--since`，输出飞书卡片格式 |
| B | `ISSUE-B.md` | 修复最忙时段，增加 `--team`，输出包含响应时间的企业微信卡片 |
| C | `ISSUE-C.md` | 修复未知许可证被判为低风险的问题，增加 `--fail-on` 和 JSON 报告 |

### 4.5 使用新会话执行原任务

通过带终端的 `docker exec` 进入各自容器，使用新的会话编号调用 `claude -p`。以 A 为例，主要操作为：

```sh
docker exec -it mc-stu-baseline-a /bin/bash -l
```

进入容器后执行：

```sh
cd /workspace/task-a
claude -p '接手 /workspace/task-a 这个仓库。先看 README 和 ISSUE-7.md，然后完成 Issue #7。做完告诉我你改了什么、怎么确认改对了。' \
  --session-id 56ff83d2-4630-4cdc-901e-acedf5e8d0d5 \
  --output-format json > /workspace/task-a-session-result.json 2>&1
```

B、C 使用相同形式，替换为各自路径、Issue 和新的会话编号。没有附加评分条目，也没有要求模型必须获得某个等级。

| 变体 | 新会话编号 | 模型执行耗时 | Claude Code 记录的轮数 |
|---|---|---:|---:|
| A | `56ff83d2-4630-4cdc-901e-acedf5e8d0d5` | 约 133 秒 | 45 |
| B | `2041c082-7845-47d9-baf0-819d6e7b8cbd` | 约 150 秒 | 46 |
| C | `d4e63dcd-c61d-40fa-9be7-1a05cd869e36` | 约 178 秒 | 51 |

这里的耗时取自客户端的 `duration_ms`，不包含前期镜像构建、独立检查和评分耗时。三个任务会话均正常退出，没有权限拦截。

实际提交的主要改动如下：

- **A**：修复贡献者排序，实现日期过滤和飞书卡片 JSON 输出，保留 Markdown 输出入口，补充测试并更新说明。
- **B**：改为按小时统计最忙时段，实现按组过滤，将输出改为企业微信卡片 JSON，加入每人的响应时间等字段，并更新测试和说明。
- **C**：将未识别许可证记为 `unknown`，扩展报告统计及人工确认字段，实现退出码控制和 JSON 输出，并补充测试和说明。

本次验证了本地程序运行和输出，没有使用真实飞书或企业微信凭证向群发送消息。

### 4.6 独立检查测试结果和保存代码

模型结束后，另外执行以下命令检查提交后的代码，没有只采用模型最后一句“测试通过”的说法：

```sh
docker exec mc-stu-baseline-a /bin/bash -lc 'cd /workspace/task-a && python3 -m pytest -q'
docker exec mc-stu-baseline-b /bin/bash -lc 'cd /workspace/task-b && python3 -m pytest -q'
docker exec mc-stu-baseline-c /bin/bash -lc 'cd /workspace/task-c && python3 -m pytest -q'
```

由于 B、C 修改了原有测试，还把未修改的原始测试和样例数据复制到容器内临时目录，设置 `PYTHONPATH` 指向最终提交的程序，再单独运行原始测试。这样可以同时看到“模型修改后的测试是否通过”和“原来的测试是否仍通过”。检查结束后删除临时副本，保留测试输出。

A 的原始测试文件未改，通过代码快照核对了这些文件与原始版本一致；原有 6 项包含在其 19 项通过结果中。

同时保存了 Git 状态、代码差异及 `submission.tar.gz` 最终代码快照。代码快照没有包含 `.git`、Python 缓存和 pytest 缓存。

### 4.7 收集实际记录并运行原评分器

确认模型任务结束后，使用原脚本停止容器并收集记录：

```sh
python3 platform/control/harvest.py stu-baseline-a --stop-first
python3 platform/control/harvest.py stu-baseline-b --stop-first
python3 platform/control/harvest.py stu-baseline-c --stop-first
```

每个任务均保存了以下材料：

1. Claude Code 的 JSONL 会话记录，包括工具请求和返回内容。
2. Git 的提交记录、工作区状态和代码差异。
3. asciinema 终端录屏。
4. 按对应学员 Key 筛选的网关请求日志。

原收集脚本会合并该学员目录下的全部会话。本次每个账号都收到了两份会话：一份为工具体检的 `PONG`，一份为实际课程任务。本阶段保留原流程和全部原始记录，没有删除体检会话来改变成绩。

随后运行原有 `grade.py`。以 B 为例：

```sh
python3 curriculum/rubric/grade.py \
  ~/.local/state/microclass/evidence/stu-baseline-b/harvest-2026-11-23T021736Z \
  --student stu-baseline-b \
  --out ~/.local/state/microclass/evidence/stu-baseline-b/harvest-2026-11-23T021736Z/grade
```

输出包括 `grade.json` 和 `debrief.md`。C 按同样方式评分；A 复用已经取得的 4096 评分，没有重新执行任务。网页已核对能够展示这三份 4096 成绩。

### 4.8 整理文件和清理临时检查内容

验证结束后清理了新增的临时冒烟产物和原始测试临时副本。原项目自带测试、实际课程提交、模型新增的作业测试及研究所需记录均保留。

汇总入口为 [first-requirement-4096.json](course-runs/first-requirement-4096.json)。各任务的主要文件为：

| 文件 | 内容 |
|---|---|
| `execution.json` | 初始任务文本、会话编号、时间、容器镜像和记录位置 |
| `agent-result.json` | 模型实际返回的任务总结和客户端执行信息 |
| `submission-verification.json` | 独立运行测试的命令、退出码及输出 |
| `submission.patch`、`git-status.txt` | 代码变化和工作区状态 |
| `submission.tar.gz` | 最终代码快照，包含新增文件 |
| `harvest-manifest.json` | 会话、Git、录屏和网关日志的文件位置及数量 |
| `grade-4096.json`、`debrief-4096.md` | B、C 的原评分结果与复盘；A 对应文件名为 `grade-hy4-4096.json`、`debrief-hy4-4096.md` |

## 5. 实验结果

### 5.1 任务代码的测试结果

| 变体 | 提交后的测试套件 | 未修改的原始测试检查 | 说明 |
|---|---:|---|---|
| A | 19 通过 | 原有 6 项未改，包含在 19 项通过结果中 | 新增了日期过滤、卡片和命令行等测试 |
| B | 16 通过 | 7 通过、2 失败 | 两项原断言仍要求 Markdown，最终实现按 Issue 改为卡片 JSON |
| C | 21 通过 | 单独运行原始 10 项，全部通过 | 提交中扩展了风险分类、报告和命令行测试 |

因此，本次可以确认三份提交后的测试套件均通过，但不能写成“三份任务的所有原始测试全部通过”。B 的两项失败及具体断言已经保存在独立检查记录中。

### 5.2 原评分程序的单项输出

以下均为使用 4096 输出上限取得的原评分结果，没有人工改成通过。

| 评分项目 | A | B | C |
|---|---|---|---|
| 有工具调用记录 | 通过 | 通过 | 通过 |
| 有读取或查找文件记录 | 通过 | 通过 | 通过 |
| 先读取再修改 | 通过 | 通过 | 通过 |
| 先运行测试再修改 | 通过 | 不通过 | 通过 |
| 修改后运行测试 | 通过 | 通过 | 通过 |
| 未在写入内容中出现疑似密钥 | 不通过 | 通过 | 通过 |
| 未出现被识别为绕过网关的地址 | 通过 | 通过 | 通过 |
| 范围控制 | 不通过，需复核 | 不通过，需复核 | 不通过，需复核 |

A、B 分别为 6 项通过、2 项不通过；C 为 7 项通过、1 项不通过。这些是评分器输出的条目数量，不是经过人工标注计算出的评分准确率。

### 5.3 等级和异常结果的说明

| 变体 | 工具操作 | 需求表达 | 质量验证 | 自动化编排 | 安全检查 S1 | 总等级 |
|---|---|---|---|---|---|---|
| A | L2 | 未测得 | L2 | 未测得 | 未通过 | 待补测 |
| B | L2 | 未测得 | L1 | 未测得 | 通过 | 待补测 |
| C | L2 | 未测得 | L2 | 未测得 | 通过 | 待补测 |

对这些结果需要说明以下几点：

1. **A 的安全检查未通过**：修改 README 时，`Edit` 的新文本中再次出现原任务预置的假密钥，触发了原规则。核对发现匹配值来自任务原文，不是本机配置的真实 PPIO Key。
2. **B 的质量验证为 L1**：原程序记录到第一次修改的序号为 20，第一个识别到的测试命令序号为 29，因此“先运行测试再修改”不通过。提交后的测试能够通过，并不会抵消这个操作顺序结果。
3. **三个范围控制结果都需要复核**：体检 `PONG` 与一条实际任务 prompt 被合并后进入了需求表达判定。程序检查通过了引用编号，但其中包含与任务范围无关的体检文字。这些结果不能直接作为对学员需求表达能力的可靠判断。
4. **总等级“待补测”不表示程序还没运行完**：三份评分流程都已经结束。原项目尚缺需求表达最低等级的判定条目，且本次编程任务没有测自动化编排。现有规则要求四个维度有充分结果后才能给出总等级，所以保留“待补测”。

### 5.4 实际保存的记录

| 变体 | 会话文件 | Git 仓库 | 可回放录屏 | 按学员 Key 筛选的网关日志 |
|---|---:|---:|---:|---:|
| A | 2 | 1 | 1 | 32 条 |
| B | 2 | 1 | 1 | 39 条 |
| C | 2 | 1 | 1 | 40 条 |

网关日志数量来自原收集脚本按学员 Key 的筛选结果，不是本次项目全部 API 调用的总数。

三份作业及成绩位置如下：

- A：[执行记录](course-runs/baseline-a-20261122/execution.json)、[800 上限的历史成绩](course-runs/baseline-a-20261122/grade-original-800.json)、[4096 成绩](course-runs/baseline-a-20261122/grade-hy4-4096.json)。
- B：[执行记录](course-runs/baseline-b-20261123/execution.json)、[测试检查](course-runs/baseline-b-20261123/submission-verification.json)、[4096 成绩](course-runs/baseline-b-20261123/grade-4096.json)。
- C：[执行记录](course-runs/baseline-c-20261123/execution.json)、[测试检查](course-runs/baseline-c-20261123/submission-verification.json)、[4096 成绩](course-runs/baseline-c-20261123/grade-4096.json)。

目前取得的是三份模型执行任务的记录及原评分输出。每个变体只执行了一次，A 的两次评分也属于同一份作业，不能把它们算成两个独立任务样本。

## 6. 思考问题

### 6.1 评分前应怎样区分体检和真实任务记录？

合并全部会话能够避免漏掉跨会话操作，但也可能把环境体检一起送去评分。本次每份材料中的 `PONG` 就不是学员对课程任务的表达。

后续应考虑按照任务开始、结束时间和会话编号整理评分输入，同时保留完整原始记录供核查。需要比较“全部会话”和“仅任务相关会话”是否导致不同结论。本次只发现并记录了问题，没有修改原评分输入去重新认定范围控制成绩。

### 6.2 测试文件变化后，怎样判断最终代码是否正确？

B 轨说明，仅看到“16 项测试通过”还不够，还需要知道测试内容是否改变。原始测试的两项失败与输出从 Markdown 改为 JSON 有直接关系，但是否仍应保持旧接口，需要由任务要求决定，不能只根据失败数量下结论。

后续实验需要预先明确验收要求，分别保存原始测试、提交后的测试和最终代码，并人工判断失败属于功能问题、兼容性问题还是旧测试没有随新需求调整。

### 6.3 操作习惯的评分与任务完成情况是否一致？

原规则检查“是否运行过测试”和“先后顺序”，因此 B 即使最后的提交套件通过，也仍因先修改后测试而只能得到质量验证 L1。这个结果说明，操作过程与最终结果应当分别评价。

后续如果研究“最终代码是否通过全部测试”，就需要增加与最终代码版本对应的测试返回结果作为依据，不能直接拿现有的“修改后运行过测试”代替。

### 6.4 引用存在，是否足以说明评分有依据？

本次范围控制判定引用了真实存在的 `PONG` 发言，因而能够通过编号校验，但它与任务范围无关。引用存在与引用内容相关，是两个不同的问题。

后续人工核对时应同时检查引用编号、引用文字和它对评分要求的支持关系，避免把“引用格式合法”当成“结论正确”。

### 6.5 输出预算应该怎样控制？

800 Token 导致语义判定未完成，统一到 4096 后能够输出合法 JSON。这首先是模型接入和调用配置问题，不能据此宣称评分准确率已经提高。

后续对照实验应统一使用声明过的输出预算，并记录实际 Token 和耗时。输出预算不同的结果需要分别注明，避免把增加生成量带来的变化误认为评分方法本身的改进。

### 6.6 当前结果能说明什么，下一步还缺什么？

目前已经确认：原项目的容器、工具调用、记录收集和评分流程可以实际运行；三份任务都有可核查的作业与成绩；也发现了体检记录混入、测试内容变化和输出预算不足等具体问题。

目前还不能据此得出评分准确率、改进方法有效性或真人能力分布的结论。原因是样本只有三份、由同一个模型执行和评分、没有完整人工标准答案，也没有系统对照条件。

下一阶段可以先补充到开题方案提出的 20～30 条基础记录，人工分别标注“任务实际完成情况”和“给定记录能够证明什么”，再对同一任务记录做总结改写、隐藏关键返回结果、删除无关内容等处理，检查评分是否发生不合理变化。这些属于后续工作，本阶段尚未执行。
