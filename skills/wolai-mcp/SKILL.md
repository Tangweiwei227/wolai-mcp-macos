---
name: wolai-mcp
description: 通过 wolai MCP 协议操作 wolai 笔记（macOS 适配版）。支持读取页面/大纲/块内容、创建/删除/更新文档、搜索文档、Section 级编辑、块级精确操作、多栏布局等。当用户配置了 WOLAI_MCP_TOKEN 时优先使用此 skill。触发场景：「读取 wolai 页面」、「搜索 wolai 文档」、「删除 wolai 页面」、「修改 wolai 内容」、「存入 wolai 笔记」等。
runtime: macos
credentials:
  - name: WOLAI_MCP_TOKEN
    description: "wolai MCP Token，用户级令牌，在 wolai → 个人设置 → MCP 接入 中创建，以 sk- 开头"
    required: true
source:
  type: github
  url: https://github.com/cizixiu/wolai-mcp-skill
---

# wolai MCP Skill (macOS)

通过 wolai 官方 MCP 协议操作笔记。MCP 服务地址：`https://api.wolai.com/v1/mcp`

本 skill 已从原版 (Windows PowerShell) 适配为 **macOS / zsh / Python / curl**。

---

## Setup（macOS）

### 1. 获取 MCP Token

1. 打开 https://www.wolai.com 并登录
2. 左上角消息箱图标右侧的三个点 → **个人设置**
3. 左侧栏点击 **「MCP 接入」**
4. 右上角点击 **创建 Token**，复制 Token（以 `sk-` 开头）

### 2. 配置环境变量到 macOS

#### 方法 A：写入 shell rc 文件（推荐）

```bash
# 当前 shell 是 zsh（macOS 默认）
echo 'export WOLAI_MCP_TOKEN="sk-你的Token"' >> ~/.zshrc
source ~/.zshrc

# 如果用 bash
# echo 'export WOLAI_MCP_TOKEN="sk-你的Token"' >> ~/.bash_profile
# source ~/.bash_profile
```

#### 方法 B：launchctl 全局生效（GUI 应用也可读取）

```bash
launchctl setenv WOLAI_MCP_TOKEN "sk-你的Token"
```

> 注意：`launchctl setenv` 在重启后失效。如需开机自动加载，请创建 `~/Library/LaunchAgents/com.user.wolaienv.plist` 启动项。

#### 方法 C：当前会话临时生效

```bash
export WOLAI_MCP_TOKEN="sk-你的Token"
```

### 3. 凭证预检（zsh）

```bash
if [ -z "$WOLAI_MCP_TOKEN" ]; then
  echo "❌ 未检测到 WOLAI_MCP_TOKEN，请先按上方 Setup 配置"
  exit 1
fi
echo "✅ Token 已配置"
```

---

## 核心调用：curl 一行式（zsh / bash）

```bash
wolai_call() {
  local tool="$1"; shift
  local args_json="${1:-{\}}"
  curl -sS -X POST "https://api.wolai.com/v1/mcp" \
    -H "Authorization: Bearer $WOLAI_MCP_TOKEN" \
    -H "Content-Type: application/json; charset=utf-8" \
    -H "Accept: application/json, text/event-stream" \
    -d "$(jq -n --arg t "$tool" --argjson a "$args_json" \
      '{jsonrpc:"2.0", id:(now*1000|floor), method:"tools/call", params:{name:$t, arguments:$a}}')" \
    | sed -n 's/^data: //p' \
    | jq -r '.result.content[0].text' \
    | jq .
}

# 示例：搜索文档（注意：实际工具名是 search_docs，不是 search_pages）
wolai_call "search_docs" '{"query":"会议纪要","limit":5}'

# 示例：获取大纲
wolai_call "get_page_outline" '{"page_id":"xxx"}'
```

> 依赖：`jq`（`brew install jq`）。

---

## Python 核心调用函数（推荐，跨平台一致）

```python
import os, json, random, time, logging, requests

WOLAI_MCP_URL = "https://api.wolai.com/v1/mcp"
logger = logging.getLogger("wolai_mcp")
logging.basicConfig(level=logging.INFO)

def _token():
    t = os.environ.get("WOLAI_MCP_TOKEN")
    if not t:
        raise RuntimeError("缺少 WOLAI_MCP_TOKEN 环境变量，请先按 Setup 配置")
    return t

def invoke_wolai_mcp(tool: str, args: dict | None = None, timeout: int = 30, retry: int = 3):
    args = args or {}
    headers = {
        "Authorization": f"Bearer {_token()}",
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json, text/event-stream",
    }
    body = {
        "jsonrpc": "2.0",
        "id": random.randint(1, 99999),
        "method": "tools/call",
        "params": {"name": tool, "arguments": args},
    }
    last = None
    for attempt in range(1, retry + 1):
        try:
            r = requests.post(WOLAI_MCP_URL, headers=headers,
                              data=json.dumps(body).encode("utf-8"), timeout=timeout)
            data_line = next((l for l in r.text.splitlines() if l.startswith("data:")), None)
            if not data_line:
                raise RuntimeError("SSE 响应解析失败：未找到 data 行")
            result = json.loads(data_line[len("data:"):].strip())
            if result.get("error"):
                e = result["error"]
                raise RuntimeError(f"Wolai API 错误: {e.get('message')} (代码: {e.get('code')})")
            return json.loads(result["result"]["content"][0]["text"])
        except Exception as e:
            last = e
            logger.warning(f"[WolaiMCP] {tool} 失败 ({attempt}/{retry}): {e}")
            if attempt < retry:
                time.sleep(0.5 * attempt)
    raise RuntimeError(f"Wolai MCP 调用失败 (重试 {retry} 次): {last}")

# 便捷函数（注意：实际 MCP 工具名是 *_doc / *_docs，不是 *_page / *_pages）
def create_page(parent_id, title):
    r = invoke_wolai_mcp("create_doc", {"parent_id": parent_id, "title": title})
    pid = r["data"]["id"]
    return {"id": pid, "url": f"https://www.wolai.com/{pid}"}

def search_pages(query, limit=10):
    return invoke_wolai_mcp("search_docs", {"query": query, "limit": limit}).get("data", [])

def get_page_outline(page_id):
    return invoke_wolai_mcp("get_page_outline", {"page_id": page_id})

def get_section_content(page_id, section_id):
    return invoke_wolai_mcp("get_section_content", {"page_id": page_id, "section_id": section_id})

def insert_under_heading(page_id, target_section_id, blocks, placement="append_inside"):
    return invoke_wolai_mcp("insert_under_heading", {
        "page_id": page_id, "target_section_id": target_section_id,
        "placement": placement, "blocks": blocks,
    })

def create_block(parent_id, blocks):
    return invoke_wolai_mcp("create_block", {"parent_id": parent_id, "blocks": blocks})

def list_pages(category=None, limit=50):
    args = {"limit": limit}
    if category: args["category"] = category
    return invoke_wolai_mcp("list_docs", args)

def get_page(page_id, include_blocks=False):
    return invoke_wolai_mcp("get_doc", {"page_id": page_id, "include_blocks": include_blocks})

def delete_page(page_id, forever=False):
    args = {"page_id": page_id}
    if forever: args["forever"] = True
    return invoke_wolai_mcp("delete_doc", args)

def update_page(page_id, **kwargs):
    kwargs["page_id"] = page_id
    return invoke_wolai_mcp("update_doc", kwargs)

def patch_block_content(block_id, patches):
    return invoke_wolai_mcp("patch_block_content", {"block_id": block_id, "patches": patches})

def locate_section(page_id, query):
    return invoke_wolai_mcp("locate_section", {"page_id": page_id, "query": query})
```

依赖：`pip install requests`

---

## 快速入门（5 个最常用场景）

### 1. 搜索页面
```python
for p in search_pages("会议纪要", limit=5):
    print(p["id"], "|", p["title"])
```

### 2. 创建页面
```python
page = create_page(parent_id="父页面ID或空间ID", title="新页面")
print(page["url"])
```

### 3. 在页面追加内容
```python
outline = get_page_outline("页面ID")
sec_id = outline["data"]["sections"][0]["section_id"]
insert_under_heading("页面ID", sec_id, blocks=[
    {"type": "text", "content": "新追加的内容"},
    {"type": "callout", "content": "重要", "icon": {"type": "emoji", "icon": "⚡"}},
])
```

### 4. 批量创建块
```python
create_block("页面ID", blocks=[
    {"type": "heading", "content": "任务清单", "level": 2},
    {"type": "todo_list_pro", "content": "开发新功能", "task_status": "todo"},
    {"type": "todo_list_pro", "content": "修复Bug", "task_status": "doing"},
    {"type": "divider"},
    {"type": "code", "content": "console.log('hello')", "language": "javascript"},
])
```

### 5. 读取页面内容
```python
outline = get_page_outline("页面ID")
for s in outline["data"]["sections"]:
    print(s["section_id"], s.get("heading", ""), s.get("preview", ""))

sec = get_section_content("页面ID", "section_id")
for b in sec["data"]["blocks"]:
    print(b.get("content", ""))
```

---

## 工具决策表

| 用户意图 | 优先工具 | 备注 |
|---------|---------|------|
| 列出顶级页面 | `list_docs` | 私有/收藏分类 |
| 获取页面元信息 | `get_doc` | 标题、图标、封面 |
| 搜索文档 | `search_docs` | 按标题关键词 |
| 获取页面大纲 | `get_page_outline` | 轻量，先用这个 |
| 读取某章节内容 | `get_section_content` | 配合 outline 使用 |
| 读取所有块 | `get_page_blocks` | 最后手段 |
| 创建新页面 | `create_doc` | |
| 更新页面标题/封面 | `update_doc` | |
| 删除页面 | `delete_doc` | 默认移入回收站 |
| 列出内置题头图 | `list_builtin_covers` | 供 update_doc 使用 |
| 在标题下追加内容 | `insert_under_heading` | 最常用写入方式 |
| 重写某章节 | `rewrite_section` | |
| 移动章节 | `move_section` | |
| 删除章节 | `delete_section` | |
| 定位章节 | `locate_section` | 自然语言定位 |
| 创建块 | `create_block` | 精确创建任意类型块 |
| 精确插入块 | `insert_blocks_relative` | 相对现有块插入 |
| 获取块信息 | `get_block` | 查看单个块详情 |
| 修改块内容 | `patch_block_content` | 局部替换/追加 |
| 替换块 | `replace_block` | 整块替换 |
| 更新块属性 | `update_block` | 标题/样式/状态等 |
| 删除块 | `delete_block` | 删除单个块 |
| 创建多栏布局 | `create_column_layout` | 2-5 栏 |
| 创建上传会话 | `create_upload_session` | 媒体文件上传 |

---

## 块类型与参数（同原版）

### 文本类
```json
{"type":"text","content":"普通文本"}
{"type":"heading","content":"标题","level":1}
{"type":"quote","content":"引用"}
{"type":"callout","content":"提示","icon":{"type":"emoji","icon":"💡"}}
{"type":"bull_list","content":"无序列表"}
{"type":"enum_list","content":"有序列表"}
{"type":"toggle_list","content":"折叠块"}
{"type":"todo_list","content":"待办","checked":false}
{"type":"todo_list_pro","content":"任务","task_status":"todo"}
{"type":"divider"}
```

### 代码 / 媒体 / 表格 / 其他
```json
{"type":"code","content":"print('hi')","language":"python","code_setting":{"line_number":true}}
{"type":"image","link":"https://...","caption":"描述"}
{"type":"video","link":"https://..."}
{"type":"audio","link":"https://..."}
{"type":"file","link":"https://..."}
{"type":"bookmark","link":"https://..."}
{"type":"embed","original_link":"https://..."}
{"type":"simple_table","table_content":[["列1","列2"],["值1","值2"]],"table_setting":{"has_header":true}}
{"type":"progress_bar","progress":75}
{"type":"block_equation","content":"E=mc^2"}
{"type":"page","content":"子页面","icon":{"type":"emoji","icon":"📄"}}
```

### 富文本 content（带样式）
```json
[
  {"title":"加粗","bold":true},
  {"title":"斜体","italic":true},
  {"title":"链接","link":"https://..."},
  {"title":"行内代码","inline_code":true},
  {"title":"红字","front_color":"red"},
  {"title":"行内公式","type":"equation","title":"E=mc^2"},
  {"title":"页面引用","type":"bi_link","title":"某页","block_id":"xxx"}
]
```

---

## 常用参数速查

| 参数 | 可选值 |
|------|--------|
| `placement` | `prepend_inside` / `append_inside` / `before` / `after` / `before_target` / `after_target` |
| `category` | `private` / `favorite` |
| `level` | `1` / `2` / `3` |
| `task_status` | `todo` / `doing` / `done` / `cancel` |
| `font_family` | `default` / `simsun` / `kaiti` |
| `line_spacing` | `default` / `compact` / `loose` |
| `block_front_color` | `default` / `gray` / `brown` / `orange` / `yellow` / `green` / `blue` / `indigo` / `purple` / `pink` / `red` |
| `block_back_color` | `default_background` / `cultured_background` / `light_gray_background` / `apricot_background` / `vivid_tangerine_background` / `blond_background` / `aero_blue_background` / `uranian_blue_background` / `lavender_blue_background` / `pale_purple_background` / `pink_lavender_background` / `light_pink_background` |
| `language` | `python` / `javascript` / `typescript` / `java` / `go` / `rust` / `bash` / `sql` / `json` / `yaml` / `markdown` / `html` / `css` / `mermaid` 等 |
| `icon.type` | `emoji` / `link` / `font_awesome` |

---

## 错误处理

| 错误 | 原因 | 解决方案 |
|------|------|---------|
| 401 Unauthorized | Token 无效或过期 | 检查 `WOLAI_MCP_TOKEN` |
| 403 Forbidden | 无页面权限 | 在页面协作中添加应用权限 |
| 404 Not Found | 页面/块 ID 不存在 | 检查 ID |
| 429 Too Many Requests | 请求过频 | 降低调用频率 |

---

## 注意事项

- 页面 ID 取自 URL：`wolai.com/` 后面那段
- MCP Token 以 `sk-` 开头，与 REST API Token（32 位 hex）不同
- 读取大页面时先 `get_page_outline`，按需取 section，避免浪费 token
- `delete_doc` 默认进回收站；`forever:true` 才永久删除
- macOS 上 GUI 应用启动时不会读取 `~/.zshrc`，若需让 Claude Code 桌面应用读到 Token，请用 `launchctl setenv` 或开机启动脚本

---

## 与原版差异

| 项 | 原版 | macOS 版 |
|---|---|---|
| 运行时 | windows-powershell | macOS（Python/curl） |
| 环境变量配置 | sysdm.cpl / setx / 注册表 | `~/.zshrc` / `launchctl setenv` |
| 主调用 | `Invoke-WolaiMcp` (PowerShell) | `invoke_wolai_mcp()` (Python) 或 `wolai_call` (zsh+jq) |
| 编码处理 | `[Console]::OutputEncoding` | macOS 默认 UTF-8，无需处理 |
| `disable: true` 字段 | 保留 | 已移除（macOS 端启用） |
