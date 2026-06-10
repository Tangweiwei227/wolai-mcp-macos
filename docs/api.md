# wolai MCP API Reference

> 23 tools exposed by wolai's MCP endpoint at `https://api.wolai.com/v1/mcp`.
> Run `wolai_tools` to dump the live list with descriptions.

## Tool decision table

| Intent | Tool | Note |
|---|---|---|
| List top-level docs | `list_docs` | |
| Get doc metadata | `get_doc` | param: `doc_id` |
| Search docs | `search_docs` | by title keyword |
| Get page outline | `get_page_outline` | lightweight — try first |
| Read one section | `get_section_content` | use after outline |
| Read all blocks | `get_page_blocks` | heavy |
| Create doc | `create_doc` | |
| Update doc title/cover/settings | `update_doc` | |
| Delete doc | `delete_doc` | trash by default; `forever:true` to purge |
| List built-in covers | `list_builtin_covers` | for `update_doc` |
| Append under heading | `insert_under_heading` | most common write |
| Rewrite section | `rewrite_section` | |
| Move section | `move_section` | |
| Delete section | `delete_section` | |
| Locate section by NL | `locate_section` | |
| Create block | `create_block` | any block type |
| Insert block relative to anchor | `insert_blocks_relative` | before/after a block |
| Get one block | `get_block` | |
| Patch block content | `patch_block_content` | replace_all / replace_text / append |
| Replace block | `replace_block` | swap whole block |
| Update block attrs | `update_block` | title, style, status, etc |
| Delete block | `delete_block` | |
| Create column layout | `create_column_layout` | 2–5 columns |

## Block types

### Text
```json
{"type":"text", "content":"plain text"}
{"type":"heading", "content":"H1", "level":1}
{"type":"quote", "content":"quote"}
{"type":"callout", "content":"tip", "icon":{"type":"emoji","icon":"💡"}}
{"type":"bull_list", "content":"item"}
{"type":"enum_list", "content":"item"}
{"type":"toggle_list", "content":"toggle"}
{"type":"todo_list", "content":"todo", "checked":false}
{"type":"todo_list_pro", "content":"task", "task_status":"todo"}
{"type":"divider"}
```

### Code
```json
{"type":"code", "content":"print('hi')", "language":"python",
 "code_setting":{"line_number":true,"line_break":false,"ligatures":true}}
```

### Media
```json
{"type":"image", "link":"https://...", "caption":"desc"}
{"type":"video", "link":"https://..."}
{"type":"audio", "link":"https://..."}
{"type":"file",  "link":"https://..."}
{"type":"bookmark", "link":"https://..."}
{"type":"embed",    "original_link":"https://..."}
```

> Empty media block (for upload session): just `{"type":"image"}` without link.

### Table
```json
{"type":"simple_table",
 "table_content":[["c1","c2"],["v1","v2"]],
 "table_setting":{"has_header":true}}
```

### Other
```json
{"type":"progress_bar", "progress":75}
{"type":"block_equation", "content":"E = mc^2"}
{"type":"page", "content":"sub page", "icon":{"type":"emoji","icon":"📄"}}
```

### Rich text (in `content` field)
```json
[
  {"title":"normal"},
  {"title":"bold","bold":true},
  {"title":"italic","italic":true},
  {"title":"link","link":"https://..."},
  {"title":"inline code","inline_code":true},
  {"title":"red","front_color":"red"},
  {"title":"red bg","back_color":"light_pink_background"},
  {"title":"E=mc^2","type":"equation"},
  {"title":"page ref","type":"bi_link","block_id":"xxx"}
]
```

## Common parameter values

| Parameter | Values |
|---|---|
| `placement` | `prepend_inside` / `append_inside` / `before` / `after` / `before_target` / `after_target` |
| `category` | `private` / `favorite` |
| `level` | `1` / `2` / `3` |
| `task_status` | `todo` / `doing` / `done` / `cancel` |
| `font_family` | `default` / `simsun` / `kaiti` |
| `line_spacing` | `default` / `compact` / `loose` |
| `block_front_color` | `default` / `gray` / `brown` / `orange` / `yellow` / `green` / `blue` / `indigo` / `purple` / `pink` / `red` |
| `block_back_color` | `default_background` / `cultured_background` / `light_gray_background` / `apricot_background` / `vivid_tangerine_background` / `blond_background` / `aero_blue_background` / `uranian_blue_background` / `lavender_blue_background` / `pale_purple_background` / `pink_lavender_background` / `light_pink_background` |
| `language` | `python` `javascript` `typescript` `java` `go` `rust` `bash` `sql` `json` `yaml` `markdown` `html` `css` `mermaid` ... |
| `icon.type` | `emoji` / `link` / `font_awesome` |

## HTTP error reference

| Status | Cause | Fix |
|---|---|---|
| 401 | Token invalid/expired | Regenerate in wolai 个人设置 → MCP 接入 |
| 403 | App not authorized for this page | Add MCP App as collaborator |
| 404 | Page/block id doesn't exist | Verify ID from URL |
| 429 | Rate limited | Slow down; retry with backoff |
