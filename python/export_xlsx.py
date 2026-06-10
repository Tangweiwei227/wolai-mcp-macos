"""Export a wolai page's first table block to .xlsx with original styling."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).parent))
from wolai_mcp import get_page_blocks, get_block  # noqa: E402


def cell_text(cell: dict) -> str:
    parts = []
    for x in cell.get("content", []):
        if not isinstance(x, dict):
            continue
        t = x.get("title", "")
        if x.get("type") == "equation":
            t = f"$${t}$$"
        parts.append(t)
    return "".join(parts)


def export(page_id: str, out_path: Path) -> None:
    blocks = get_page_blocks(page_id)
    table_blocks = [b for b in blocks if b.get("type") == "table"]
    if not table_blocks:
        sys.exit(f"No table block found on page {page_id}")

    if len(table_blocks) > 1:
        print(f"Found {len(table_blocks)} tables, exporting the first one.")

    tb = get_block(table_blocks[0]["id"])["data"]["block"]
    rows = tb.get("table_content", [])
    widths = tb.get("table_setting", {}).get("column_widths", [])

    data = [[cell_text(c) for c in row] for row in rows]
    while data and all(not v.strip() for v in data[-1]):
        data.pop()
    if not data:
        sys.exit("Table is empty")

    wb = Workbook()
    ws = wb.active
    ws.title = "wolai"

    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="305496", end_color="305496",
                              fill_type="solid")
    border = Border(
        left=Side(style="thin", color="BFBFBF"),
        right=Side(style="thin", color="BFBFBF"),
        top=Side(style="thin", color="BFBFBF"),
        bottom=Side(style="thin", color="BFBFBF"),
    )
    body_align = Alignment(vertical="center", wrap_text=True)
    head_align = Alignment(vertical="center", horizontal="center")

    for r_idx, row in enumerate(data, start=1):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = border
            if r_idx == 1:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = head_align
            else:
                cell.alignment = body_align

    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(
            12, min(60, round(w / 7, 1))
        )
    if not widths:
        for i in range(1, len(data[0]) + 1):
            ws.column_dimensions[get_column_letter(i)].width = 22

    ws.row_dimensions[1].height = 28
    for r in range(2, len(data) + 1):
        ws.row_dimensions[r].height = 30
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    print(f"saved: {out_path} ({len(data)} rows x {len(data[0])} cols)")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Export a wolai page's first table to xlsx",
    )
    ap.add_argument("page_id")
    ap.add_argument("output", nargs="?", default="./wolai_export.xlsx")
    args = ap.parse_args()
    export(args.page_id, Path(args.output))


if __name__ == "__main__":
    main()
