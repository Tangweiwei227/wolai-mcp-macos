"""Append blocks to the bottom of an existing page."""
from wolai_mcp import get_page_outline, insert_under_heading, invoke

PAGE_ID = "REPLACE_WITH_YOUR_PAGE_ID"

# locate the last section by natural language
loc = invoke("locate_section", {
    "page_id": PAGE_ID,
    "query": "底部最后一个章节",
})
last_section_id = loc["data"]["sections"][-1]["section_id"]

insert_under_heading(
    page_id=PAGE_ID,
    target_section_id=last_section_id,
    placement="append_inside",
    blocks=[
        {"type": "divider"},
        {"type": "heading", "content": "更新日志", "level": 3},
        {"type": "text", "content": "由 wolai-mcp-macos 追加于 2026-XX-XX"},
        {"type": "code", "content": 'print("hello wolai")',
         "language": "python"},
    ],
)
print("appended.")
