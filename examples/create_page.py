"""Create a new page and write some blocks into it."""
from wolai_mcp import create_doc, get_page_outline, insert_under_heading

PARENT_ID = "REPLACE_WITH_PARENT_PAGE_OR_WORKSPACE_ID"

page = create_doc(parent_id=PARENT_ID, title="今日笔记")
print(f"created: {page['url']}")

outline = get_page_outline(page["id"])
sections = outline["data"]["outline"]
if not sections:
    print("(empty page — add a heading manually first, or use create_block)")
else:
    insert_under_heading(
        page_id=page["id"],
        target_section_id=sections[0]["section_id"],
        blocks=[
            {"type": "heading", "content": "今日计划", "level": 2},
            {"type": "todo_list", "content": "完成报告", "checked": False},
            {"type": "todo_list", "content": "发送邮件", "checked": False},
            {"type": "callout", "content": "重要提醒",
             "icon": {"type": "emoji", "icon": "⚡"}},
        ],
    )
    print("blocks inserted.")
