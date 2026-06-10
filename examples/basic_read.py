"""Read a wolai page outline + first section."""
from wolai_mcp import get_page_outline, get_section_content

PAGE_ID = "f4M2DaMe65hFscjQNPLpVS"  # replace with your own

outline = get_page_outline(PAGE_ID)
title = outline["data"]["page"]["title"]
sections = outline["data"]["outline"]
print(f"📄 {title}  ({len(sections)} sections)\n")

for s in sections:
    print(f"  {s['index_path']}. {s['heading']}")
    print(f"     {s['preview'][:80]}")

if sections:
    first = sections[0]
    print(f"\n--- content of '{first['heading']}' ---")
    sec = get_section_content(PAGE_ID, first["section_id"])
    for b in sec["data"]["blocks"]:
        if b.get("type") in ("text", "heading"):
            content = "".join(
                x.get("title", "") for x in b.get("content", [])
                if isinstance(x, dict)
            )
            if content.strip():
                print(content)
