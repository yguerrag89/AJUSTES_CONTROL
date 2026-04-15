from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from core.common import format_header_date



def build_txt_content(
    movements_df: pd.DataFrame,
    serie: str,
    numero: int,
    doc_name: str,
    fecha_documento: pd.Timestamp | datetime | date | None,
) -> str:
    header = f"D,{serie},{numero},{format_header_date(fecha_documento)},{doc_name}"

    lines = [header]
    if movements_df.empty:
        return "\n".join(lines) + "\n"

    for _, row in movements_df.iterrows():
        lines.append(
            f"P,{row['CLAVE_PRODUCTO']},{row['NOMBRE_ALMACEN']},,{int(row['CANTIDAD'])},0,0"
        )

    return "\n".join(lines)



def build_txt_bytes(
    movements_df: pd.DataFrame,
    serie: str,
    numero: int,
    doc_name: str,
    fecha_documento: pd.Timestamp | datetime | date | None,
) -> bytes:
    content = build_txt_content(
        movements_df=movements_df,
        serie=serie,
        numero=numero,
        doc_name=doc_name,
        fecha_documento=fecha_documento,
    )
    return content.encode("latin-1", errors="replace")
