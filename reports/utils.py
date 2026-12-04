import csv
import io

from django.http import HttpResponse

from openpyxl import Workbook

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
)


def export_response(report_headers, rows, export_format, filename):
    """
    print("========== EXPORT DEBUG ==========")
    print("HEADERS:", repr(headers))
    print("ROWS:", repr(rows))
    print("FORMAT:", repr(export_format))
    print("FILENAME:", repr(filename))
    print("==================================")
    """

    if export_format == "csv":
        response = HttpResponse(
            content_type="text/csv"
        )

        response["Content-Disposition"] = (
            f'attachment; filename="{filename}.csv"'
        )

        writer = csv.writer(response)

        writer.writerow(report_headers)
        writer.writerows(rows)

        return response

    if export_format == "xlsx":
        workbook = Workbook()
        worksheet = workbook.active

        worksheet.append(report_headers)

        for row in rows:
            safe_row = []

            for cell in row:
                if cell is None:
                    safe_row.append("")

                elif hasattr(cell, "quantize"):
                    # Convert Decimal to float for Excel
                    safe_row.append(float(cell))

                else:
                    safe_row.append(cell)

            worksheet.append(safe_row)

        buffer = io.BytesIO()

        workbook.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
        )

        response["Content-Disposition"] = (
            f'attachment; filename="{filename}.xlsx"'
        )

        return response

    if export_format == "pdf":
        buffer = io.BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=letter,
        )

        data = [
            report_headers
        ] + [
            [str(cell) for cell in row]
            for row in rows
        ]

        table = Table(
            data,
            repeatRows=1,
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#1E40AF"),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [
                            colors.white,
                            colors.HexColor("#F4F6F8"),
                        ],
                    ),
                ]
            )
        )

        document.build([table])

        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/pdf",
        )

        response["Content-Disposition"] = (
            f'attachment; filename="{filename}.pdf"'
        )

        return response

    return HttpResponse(
        "Unsupported format",
        status=400,
    )