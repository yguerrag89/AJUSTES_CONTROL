from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from io import BytesIO

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from core.common import format_header_date


@dataclass
class ReceiptPdfConfig:
    process_name: str
    fecha_documento: pd.Timestamp | datetime | date | None
    serie_documento: str
    numero_documento: int
    nombre_documento: str


PDF_TITLE = "FORMATO DE RECEPCION DE PIEZAS"
COMPANY_NAME = "BARO INDUSTRIAL"


ENTRY_WAREHOUSE_ORDER = [
    "APROVISIONAMIENTO",
    "ALMACEN PT",
    "ALMACEN GENERAL",
]


ENTRY_NOTE = "Si existe alguna variacion, anótela en observaciones."
CORRUGADO_DESTINO_LABEL = "EMPAQUES"


def _base_styles() -> dict[str, ParagraphStyle]:
    styles = getSampleStyleSheet()
    return {
        "company": ParagraphStyle(
            "company",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=16,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1f2937"),
            spaceAfter=2,
        ),
        "title": ParagraphStyle(
            "title",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=14,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#111827"),
            spaceAfter=8,
        ),
        "meta": ParagraphStyle(
            "meta",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.4,
            leading=10,
            textColor=colors.HexColor("#1f2937"),
        ),
        "meta_label": ParagraphStyle(
            "meta_label",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.4,
            leading=10,
            textColor=colors.HexColor("#111827"),
        ),
        "section": ParagraphStyle(
            "section",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#111827"),
            spaceAfter=4,
        ),
        "note": ParagraphStyle(
            "note",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8,
            leading=9,
            textColor=colors.HexColor("#4b5563"),
        ),
        "small": ParagraphStyle(
            "small",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=8.5,
            textColor=colors.HexColor("#1f2937"),
        ),
    }


def _make_page_number(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, 0.65 * cm, f"Pagina {canvas.getPageNumber()}")
    canvas.restoreState()


def _clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _build_header_table(styles: dict[str, ParagraphStyle], *, process_label: str, destination_label: str, config: ReceiptPdfConfig) -> Table:
    fecha_doc = format_header_date(config.fecha_documento)
    documento = "RECEPCION DE CORRUGADO" if config.process_name == "salida_corrugado" else "ENTRADA DE PRODUCCION"

    left_data = [
        [Paragraph("<b>Fecha del documento:</b>", styles["meta"]), Paragraph(fecha_doc, styles["meta"])],
        [Paragraph("<b>Documento:</b>", styles["meta"]), Paragraph(documento, styles["meta"])],
    ]
    right_data = [
        [Paragraph("<b>Destino:</b>", styles["meta"]), Paragraph(destination_label, styles["meta"])],
        [Paragraph("<b>Fecha de recepcion:</b>", styles["meta"]), Paragraph("________________", styles["meta"] )],
        [Paragraph("<b>Hora de recepcion:</b>", styles["meta"]), Paragraph("________________", styles["meta"])],
        [Paragraph("<b>Recibio:</b>", styles["meta"]), Paragraph("________________________________________", styles["meta"])],
    ]

    combined = []
    for idx in range(max(len(left_data), len(right_data))):
        left = left_data[idx] if idx < len(left_data) else ["", ""]
        right = right_data[idx] if idx < len(right_data) else ["", ""]
        combined.append(left + right)

    table = Table(combined, colWidths=[3.4 * cm, 7.5 * cm, 3.4 * cm, 8.8 * cm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#9ca3af")),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d1d5db")),
                ("BACKGROUND", (0, 0), (1, -1), colors.HexColor("#f9fafb")),
                ("BACKGROUND", (2, 0), (3, -1), colors.HexColor("#f9fafb")),
            ]
        )
    )
    return table


def _build_entry_table(df: pd.DataFrame, styles: dict[str, ParagraphStyle]) -> Table:
    data = [[
        Paragraph("No.", styles["small"]),
        Paragraph("SKU", styles["small"]),
        Paragraph("Producto", styles["small"]),
        Paragraph("Cantidad documento", styles["small"]),
        Paragraph("Observaciones", styles["small"]),
    ]]

    if df.empty:
        data.append([
            Paragraph("-", styles["small"]),
            Paragraph("-", styles["small"]),
            Paragraph("Sin movimientos en este documento", styles["small"]),
            Paragraph("0", styles["small"]),
            Paragraph("", styles["small"]),
        ])
    else:
        for idx, row in enumerate(df.itertuples(index=False), start=1):
            data.append([
                Paragraph(str(idx), styles["small"]),
                Paragraph(_clean_text(row.CLAVE_PRODUCTO), styles["small"]),
                Paragraph(_clean_text(row.NOMBRE_PRODUCTO), styles["small"]),
                Paragraph(str(int(row.CANTIDAD)), styles["small"]),
                Paragraph("", styles["small"]),
            ])

    table = Table(data, repeatRows=1, colWidths=[1.1 * cm, 4.0 * cm, 11.8 * cm, 3.0 * cm, 8.0 * cm])
    table.setStyle(_common_table_style())
    return table


def _build_corrugado_table(df: pd.DataFrame, styles: dict[str, ParagraphStyle]) -> Table:
    data = [[
        Paragraph("No.", styles["small"]),
        Paragraph("SKU", styles["small"]),
        Paragraph("Corrugado", styles["small"]),
        Paragraph("Tipo", styles["small"]),
        Paragraph("Cantidad documento", styles["small"]),
        Paragraph("Observaciones", styles["small"]),
    ]]

    if df.empty:
        data.append([
            Paragraph("-", styles["small"]),
            Paragraph("-", styles["small"]),
            Paragraph("Sin movimientos en este documento", styles["small"]),
            Paragraph("-", styles["small"]),
            Paragraph("0", styles["small"]),
            Paragraph("", styles["small"]),
        ])
    else:
        for idx, row in enumerate(df.itertuples(index=False), start=1):
            data.append([
                Paragraph(str(idx), styles["small"]),
                Paragraph(_clean_text(row.CLAVE_PRODUCTO), styles["small"]),
                Paragraph(_clean_text(row.NOMBRE_PRODUCTO), styles["small"]),
                Paragraph(_clean_text(row.TIPO_CORRUGADO), styles["small"]),
                Paragraph(str(int(row.CANTIDAD)), styles["small"]),
                Paragraph("", styles["small"]),
            ])

    table = Table(data, repeatRows=1, colWidths=[1.0 * cm, 3.8 * cm, 10.0 * cm, 2.6 * cm, 3.2 * cm, 8.3 * cm])
    table.setStyle(_common_table_style())
    return table


def _common_table_style() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8.5),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("ALIGN", (1, 1), (1, -1), "LEFT"),
            ("ALIGN", (3, 1), (4, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9ca3af")),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
    )


def _build_totals_table(total_rows: int, total_pieces: int, styles: dict[str, ParagraphStyle]) -> Table:
    table = Table(
        [
            [Paragraph("<b>Total de partidas:</b>", styles["meta"]), Paragraph(str(total_rows), styles["meta"]), "", ""],
            [Paragraph("<b>Total de piezas documento:</b>", styles["meta"]), Paragraph(str(total_pieces), styles["meta"]), "", ""],
            [Paragraph("<b>Total de piezas recibidas:</b>", styles["meta"]), Paragraph("________________", styles["meta"]), "", ""],
        ],
        colWidths=[5.5 * cm, 3.0 * cm, 5.0 * cm, 12.0 * cm],
    )
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def _build_observations_box(styles: dict[str, ParagraphStyle]) -> Table:
    content = [[Paragraph("<b>Observaciones generales</b>", styles["meta"] )], ["\n"]]
    table = Table(content, colWidths=[27.4 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#9ca3af")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def _build_signature_table(styles: dict[str, ParagraphStyle]) -> Table:
    title_row = [
        Paragraph("<b>Entrego</b>", styles["meta"]),
        Paragraph("<b>Recibio</b>", styles["meta"]),
        Paragraph("<b>Vo. Bo. / Supervisor</b>", styles["meta"]),
    ]
    line = "___________________________"
    data = [
        title_row,
        [Paragraph(line, styles["meta"]), Paragraph(line, styles["meta"]), Paragraph(line, styles["meta"])],
        [
            Paragraph("Nombre y firma  -  Fecha: ______  Hora: ______", styles["small"]),
            Paragraph("Nombre y firma  -  Fecha: ______  Hora: ______", styles["small"]),
            Paragraph("Nombre y firma  -  Fecha: ______  Hora: ______", styles["small"]),
        ],
    ]
    table = Table(data, colWidths=[9.0 * cm, 9.0 * cm, 9.2 * cm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 1),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]
        )
    )
    return table


def _consolidate_entry(movements_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    work = movements_df.copy()
    if "NOMBRE_PRODUCTO" not in work.columns:
        work["NOMBRE_PRODUCTO"] = ""

    if work.empty:
        empty = pd.DataFrame(columns=["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "CANTIDAD"])
        return {warehouse: empty.copy() for warehouse in ENTRY_WAREHOUSE_ORDER}

    grouped = (
        work.groupby(["NOMBRE_ALMACEN", "CLAVE_PRODUCTO", "NOMBRE_PRODUCTO"], dropna=False, as_index=False)["CANTIDAD"]
        .sum()
        .sort_values(["NOMBRE_ALMACEN", "CLAVE_PRODUCTO", "NOMBRE_PRODUCTO"], kind="stable")
    )

    result: dict[str, pd.DataFrame] = {}
    for warehouse in ENTRY_WAREHOUSE_ORDER:
        subset = grouped[grouped["NOMBRE_ALMACEN"] == warehouse].copy()
        if not subset.empty:
            subset = subset[["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "CANTIDAD"]].reset_index(drop=True)
        else:
            subset = pd.DataFrame(columns=["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "CANTIDAD"])
        result[warehouse] = subset
    return result


def _consolidate_corrugado(movements_df: pd.DataFrame) -> pd.DataFrame:
    work = movements_df.copy()
    if work.empty:
        return pd.DataFrame(columns=["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "TIPO_CORRUGADO", "CANTIDAD"])

    if "NOMBRE_PRODUCTO" not in work.columns:
        work["NOMBRE_PRODUCTO"] = ""
    if "TIPO_CORRUGADO" not in work.columns:
        work["TIPO_CORRUGADO"] = ""

    grouped = (
        work.groupby(["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "TIPO_CORRUGADO"], dropna=False, as_index=False)["CANTIDAD"]
        .sum()
        .sort_values(["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "TIPO_CORRUGADO"], kind="stable")
        .reset_index(drop=True)
    )
    return grouped


def build_receipt_pdf_bytes(movements_df: pd.DataFrame, config: ReceiptPdfConfig) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=1.1 * cm,
        rightMargin=1.1 * cm,
        topMargin=1.0 * cm,
        bottomMargin=1.2 * cm,
        title=PDF_TITLE,
    )
    styles = _base_styles()
    story = []

    if config.process_name == "entrada_produccion":
        grouped = _consolidate_entry(movements_df)
        for idx, warehouse in enumerate(ENTRY_WAREHOUSE_ORDER):
            story.extend(
                _build_receipt_section(
                    styles=styles,
                    config=config,
                    process_label="Entrada de produccion",
                    destination_label=warehouse,
                    rows_df=grouped[warehouse],
                    is_corrugado=False,
                )
            )
            if idx < len(ENTRY_WAREHOUSE_ORDER) - 1:
                story.append(PageBreak())
    elif config.process_name == "salida_corrugado":
        grouped_corr = _consolidate_corrugado(movements_df)
        story.extend(
            _build_receipt_section(
                styles=styles,
                config=config,
                process_label="Salida de corrugado",
                destination_label=CORRUGADO_DESTINO_LABEL,
                rows_df=grouped_corr,
                is_corrugado=True,
            )
        )
    else:
        raise ValueError(f"Proceso no soportado para PDF: {config.process_name}")

    doc.build(story, onFirstPage=_make_page_number, onLaterPages=_make_page_number)
    buffer.seek(0)
    return buffer.getvalue()


def _build_receipt_section(
    *,
    styles: dict[str, ParagraphStyle],
    config: ReceiptPdfConfig,
    process_label: str,
    destination_label: str,
    rows_df: pd.DataFrame,
    is_corrugado: bool,
) -> list:
    elements: list = []
    elements.append(Paragraph(COMPANY_NAME, styles["company"]))
    elements.append(Paragraph(PDF_TITLE, styles["title"]))
    elements.append(_build_header_table(styles, process_label=process_label, destination_label=destination_label, config=config))
    elements.append(Spacer(1, 0.18 * cm))
    elements.append(Paragraph(ENTRY_NOTE, styles["note"]))
    elements.append(Spacer(1, 0.18 * cm))

    if is_corrugado:
        elements.append(_build_corrugado_table(rows_df, styles))
    else:
        elements.append(_build_entry_table(rows_df, styles))

    total_rows = len(rows_df)
    total_pieces = int(rows_df["CANTIDAD"].sum()) if not rows_df.empty else 0
    elements.append(Spacer(1, 0.16 * cm))
    elements.append(_build_totals_table(total_rows=total_rows, total_pieces=total_pieces, styles=styles))
    elements.append(Spacer(1, 0.16 * cm))
    elements.append(_build_observations_box(styles))
    elements.append(Spacer(1, 0.2 * cm))
    elements.append(_build_signature_table(styles))
    return elements
