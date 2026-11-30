# LightAI

本仓库保存完整 LightAI 工作目录中的项目源码：AI 微课堂、模型网关、Hermes Agent、启动脚本及开题实验。克隆后不需要再克隆这三个子项目。真实密钥、Docker 镜像、虚拟环境和本机终端驱动日志不上传。

| 目录或文件 | 用途 |
|---|---|
| `ai-coding-course/` | 原课程、A/B/C 编程测评任务、原批改器和学员网页 |
| `llm-gateway/` | 模型网关源码，负责模型路由、学员凭证和请求日志 |
| `hermes-agent/` | Hermes 源码，用于构建课程基础镜像 |
| `dev-tools/` | 本地启动和模型配置脚本 |
| `experiments/` | 开题实验：独立模拟学员、记录对照、评分比较和人工复核 |
| `course-runs/` | 三次原课程实跑的成绩、验证结果和提交快照 |
| [26-fall-开题2.0.md](26-fall-开题2.0.md) | 实验设计原文 |
| [AI微课堂运行与编程测评实验汇报.md](AI微课堂运行与编程测评实验汇报.md) | 已完成的三次原课程实跑及局限 |
| [开题预实验进展汇报.md](开题预实验进展汇报.md) | 千问接入后 24 条基础记录的实验过程、进度与局限 |
| [LOCAL-DEV.md](LOCAL-DEV.md) | 当前机器的环境记录和既有实验结果 |
| [docs/source-versions.json](docs/source-versions.json) | 导入时各子项目的来源和提交版本 |

## 先打开课程网页

在本仓库根目录执行：

```bash
python3 ai-coding-course/platform/web/serve.py --dev-login --dev-student stu-dev
```

浏览器打开 <http://127.0.0.1:7900>，输入 `stu-dev` 登录，可以查看课程、测评页面、能力结果和证据入口。这个命令只创建开发档案；要在网页里操作真实终端，需要先启动网关并创建学员容器。开发登录仅用于本机。

完整课程安装见 [ai-coding-course/README.md](ai-coding-course/README.md)，包括 Docker 镜像构建、创建学员、采集记录和原程序批改。整个源码可从此仓库取得，运行所需的依赖和密钥仍需按说明准备。

从新机器安装、构建网关和镜像、配置 API、操作各网页的具体步骤见 [安装与使用](docs/安装与使用.md)。

## 当前实验进度

原课程已有 A/B/C 三次实际提交和原评分结果。新的[实验程序及操作说明](experiments/README.md)支持独立模拟学员、九种记录版本、五种方法及三项消融、人工复核网页、分组统计和结果导出。千问正式预实验已采集 24 条独立记录，生成 216 个版本；HY4、DeepSeek 各 1728 份评分均已保存，本轮实验模型调用已结束。人工标签和正式实验结论尚未取得。当前状态见[实验进度](docs/实验进度.md)，完整待复核快照见 [results/pilot-20261130](results/pilot-20261130)，复核操作见[人工复核说明](docs/人工复核说明.md)。

模拟学员将使用千问 AI 平台创建的单个 API Key：

```text
STUDENT_BASE_URL=https://maas.qianwenaiapi.com/compatible-mode/v1
STUDENT_MODEL=deepseek-v4.1-flash
STUDENT_REASONING_EFFORT=low
DASHSCOPE_API_KEY=在本机配置文件中填写
```

该地址来自用户提供的控制台示例，并与[千问平台快速入门](https://platform.qianwenai.com/docs/developer-guides/getting-started/introduction)一致。阿里云 `AccessKeyId`/`AccessKeySecret` 不填入模型的 API Key 字段。
