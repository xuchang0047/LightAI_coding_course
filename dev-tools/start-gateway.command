#!/bin/zsh
set -e
export PATH="$HOME/.local/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT/llm-gateway"
if [[ -f "$HOME/.config/llm-gateway/provider.env" ]]; then
    source "$HOME/.config/llm-gateway/provider.env"
fi
CONFIGURE="$PROJECT_ROOT/dev-tools/configure-gateway.py"
GATEWAY_BASE="${MICROCLASS_GATEWAY_ADMIN:-http://127.0.0.1:7421}"
if curl --silent --fail --max-time 2 "$GATEWAY_BASE/healthz" >/dev/null; then
    echo '网关已运行，正在应用本机模型配置。'
    exec /usr/bin/python3 "$CONFIGURE"
fi
if [[ -n "${LLM_GATEWAY_PROVIDER_API_KEY:-}" ]]; then
    /usr/bin/python3 "$CONFIGURE" &
else
    echo '模型 API Key 尚未填写；网关将启动，但暂不能调用模型。'
fi
echo '模型网关：http://127.0.0.1:7421/healthz  停止服务：Control+C'
exec ./bin/llm-gateway start
