"""Excel export using openpyxl."""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


PRIMARY_HEX = "2563EB"
HEADER_FONT_COLOR = "FFFFFF"
ALT_ROW = "EFF6FF"


def generate_excel(title: str, headers: list[str], rows: list[list]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]

    header_fill = PatternFill(start_color=PRIMARY_HEX, end_color=PRIMARY_HEX, fill_type="solid")
    header_font = Font(bold=True, color=HEADER_FONT_COLOR, size=11)
    alt_fill = PatternFill(start_color=ALT_ROW, end_color=ALT_ROW, fill_type="solid")
    thin = Side(style="thin", color="E5E7EB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center")

    ws.append([title])
    ws["A1"].font = Font(bold=True, size=14, color=PRIMARY_HEX)
    ws.append([])

    ws.append(headers)
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center
        cell.border = border

    for row_idx, row in enumerate(rows, 4):
        ws.append([str(v) if v is not None else "" for v in row])
        fill = alt_fill if (row_idx % 2 == 0) else PatternFill()
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            if row_idx % 2 == 0:
                cell.fill = alt_fill
            cell.border = border
            cell.alignment = Alignment(vertical="center")

    for col_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            len(str(ws.cell(row=r, column=col_idx).value or ""))
            for r in range(3, ws.max_row + 1)
        )
        ws.column_dimensions[col_letter].width = min(max_len + 4, 40)

    ws.row_dimensions[3].height = 20

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
