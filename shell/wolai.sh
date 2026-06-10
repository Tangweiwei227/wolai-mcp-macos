#!/usr/bin/env bash
# wolai-mcp-macos zsh helper functions
# Source this file from your ~/.zshrc

WOLAI_MCP_URL="https://api.wolai.com/v1/mcp"
WOLAI_TOKENS_FILE="${WOLAI_TOKENS_FILE:-$HOME/.wolai/tokens.env}"

# Load tokens (file should define WOLAI_TOKEN_<NAME> exports)
[ -f "$WOLAI_TOKENS_FILE" ] && source "$WOLAI_TOKENS_FILE"

# Pick default profile on first load
if [ -z "$WOLAI_MCP_TOKEN" ] && [ -n "$WOLAI_TOKEN_DEFAULT" ]; then
  export WOLAI_MCP_TOKEN="$WOLAI_TOKEN_DEFAULT"
  export WOLAI_MCP_PROFILE="default"
fi

# ----- profile management -----

wolai_profiles() {
  local cur="${WOLAI_MCP_PROFILE:-default}"
  echo "Available wolai profiles:"
  for var in $(env | grep '^WOLAI_TOKEN_' | cut -d= -f1 | sort); do
    local name="${var#WOLAI_TOKEN_}"
    local lname="$(echo "$name" | tr '[:upper:]' '[:lower:]')"
    local val="${(P)var}"
    local marker=" "
    [ "$lname" = "$cur" ] && marker="*"
    printf "  %s %-12s %s...\n" "$marker" "$lname" "${val:0:8}"
  done
  echo "Active: $cur"
}

wolai_use() {
  local name="$1"
  if [ -z "$name" ]; then
    echo "current: ${WOLAI_MCP_PROFILE:-default}"
    echo "usage: wolai_use <profile>   (run 'wolai_profiles' to list)"
    return 0
  fi
  local upper="$(echo "$name" | tr '[:lower:]' '[:upper:]')"
  local var="WOLAI_TOKEN_${upper}"
  local val="${(P)var}"
  if [ -z "$val" ]; then
    echo "ERROR: profile '$name' not found (expected env var $var)"
    echo "Define it in $WOLAI_TOKENS_FILE"
    return 1
  fi
  export WOLAI_MCP_TOKEN="$val"
  export WOLAI_MCP_PROFILE="$name"
  echo "wolai -> $name"
}

# ----- core call -----

wolai_call() {
  local tool="$1"; shift
  local args="${1:-{\}}"
  if [ -z "$WOLAI_MCP_TOKEN" ]; then
    echo "ERROR: WOLAI_MCP_TOKEN not set. Run 'wolai_use <profile>' first." >&2
    return 1
  fi
  local body
  if command -v jq >/dev/null 2>&1; then
    body=$(jq -n --arg t "$tool" --argjson a "$args" \
      '{jsonrpc:"2.0", id:(now*1000|floor), method:"tools/call", params:{name:$t, arguments:$a}}')
  else
    # Fallback without jq (args must be valid JSON)
    body="{\"jsonrpc\":\"2.0\",\"id\":$(date +%s),\"method\":\"tools/call\",\"params\":{\"name\":\"$tool\",\"arguments\":$args}}"
  fi
  curl -sS -X POST "$WOLAI_MCP_URL" \
    -H "Authorization: Bearer $WOLAI_MCP_TOKEN" \
    -H "Content-Type: application/json; charset=utf-8" \
    -H "Accept: application/json, text/event-stream" \
    -d "$body" \
    | sed -n 's/^data: //p' \
    | python3 -c '
import sys, json
try:
    r = json.load(sys.stdin)
    if r.get("result", {}).get("isError"):
        print("ERROR:", r["result"]["content"][0]["text"], file=sys.stderr)
        sys.exit(1)
    text = r["result"]["content"][0]["text"]
    try:
        parsed = json.loads(text)
        print(json.dumps(parsed, ensure_ascii=False, indent=2))
    except json.JSONDecodeError:
        print(text)
except Exception as e:
    print(f"PARSE ERROR: {e}", file=sys.stderr)
    sys.exit(1)
'
}

# ----- helpers -----

wolai_tools() {
  curl -sS -X POST "$WOLAI_MCP_URL" \
    -H "Authorization: Bearer $WOLAI_MCP_TOKEN" \
    -H "Content-Type: application/json" \
    -H "Accept: application/json, text/event-stream" \
    -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
    | sed -n 's/^data: //p' \
    | python3 -c "
import sys, json
d = json.load(sys.stdin)
for t in d['result']['tools']:
    print(f\"  {t['name']:30s} {t.get('description','')[:60]}\")
"
}

wolai_outline() {
  local page_id="$1"
  if [ -z "$page_id" ]; then
    echo "usage: wolai_outline <page_id>" >&2
    return 1
  fi
  wolai_call get_page_outline "{\"page_id\":\"$page_id\"}"
}

wolai_export_xlsx() {
  local page_id="$1" out="${2:-./wolai_export.xlsx}"
  if [ -z "$page_id" ]; then
    echo "usage: wolai_export_xlsx <page_id> [out.xlsx]" >&2
    return 1
  fi
  python3 "${WOLAI_DIR:-$(dirname "${(%):-%x}")}/../python/export_xlsx.py" "$page_id" "$out"
}

wolai_dl_images() {
  local page_id="$1" dir="${2:-./wolai_imgs}"
  if [ -z "$page_id" ]; then
    echo "usage: wolai_dl_images <page_id> [out_dir]" >&2
    return 1
  fi
  python3 "${WOLAI_DIR:-$(dirname "${(%):-%x}")}/../python/download_images.py" "$page_id" "$dir"
}
