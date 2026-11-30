#!/bin/zsh
set -e
export PATH="$HOME/.local/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT/ai-coding-course"
echo '课程网页：http://127.0.0.1:7900/  开发登录：stu-dev'
echo '停止服务：Control+C。修改 Python 后需要重启；课程 Markdown 刷新页面即可。'
exec /usr/bin/python3 platform/web/serve.py --dev-login --dev-student stu-dev
