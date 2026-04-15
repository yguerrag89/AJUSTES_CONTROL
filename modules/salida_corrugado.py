from __future__ import annotations

import numpy as np
import pandas as pd

from core.common import (
    ProcessResult,
    find_col_contains,
    normalize_sku_series,
    safe_read_excel,
    to_int_clean,
)

NOMBRE_ALMACEN = "ALMACEN CORRUGADO"



def process_salida_corrugado(file_bytes: bytes, sheet_name: int | str = 0) -> ProcessResult:
    raw_df = safe_read_excel(file_bytes, sheet_name=sheet_name)
    df = raw_df.copy()

    col_clave = find_col_contains(df, "CLAVE")
    col_nombre = find_col_contains(df, "NOMBRE DEL CORRUGADO")
    col_separador = find_col_contains(df, "SEPARADOR")
    col_caja = find_col_contains(df, "CAJA")

    missing: list[str] = []
    if not col_clave:
        missing.append("CLAVE")
    if not col_nombre:
        missing.append("NOMBRE DEL CORRUGADO")
    if not col_separador:
        missing.append("SEPARADOR")
    if not col_caja:
        missing.append("CAJA")

    if missing:
        raise ValueError(
            "Faltan columnas requeridas en el Excel: "
            f"{missing}. Columnas detectadas: {raw_df.columns.tolist()}"
        )

    df = df.rename(
        columns={
            col_clave: "CLAVE",
            col_nombre: "NOMBRE_PRODUCTO",
            col_separador: "SEPARADOR",
            col_caja: "CAJA",
        }
    )

    df["CLAVE"] = normalize_sku_series(df["CLAVE"])
    df["SEPARADOR"] = pd.to_numeric(df["SEPARADOR"], errors="coerce").fillna(0)
    df["CAJA"] = pd.to_numeric(df["CAJA"], errors="coerce").fillna(0)
    df["NOMBRE_PRODUCTO"] = df["NOMBRE_PRODUCTO"].astype(str).fillna("").str.strip()

    df = df[df["CLAVE"].notna()].copy()
    df["CLAVE"] = df["CLAVE"].astype(str).str.strip()
    df = df[~df["CLAVE"].isin(["", "nan", "None"])].copy()

    df["SEPARADOR_INT"] = df["SEPARADOR"].apply(to_int_clean)
    df["CAJA_INT"] = df["CAJA"].apply(to_int_clean)

    without_qty = df[(df["SEPARADOR_INT"] <= 0) & (df["CAJA_INT"] <= 0)].copy()
    if not without_qty.empty:
        raise ValueError(
            "Hay filas sin cantidad válida en SEPARADOR ni en CAJA:\n\n"
            + without_qty[["CLAVE", "NOMBRE_PRODUCTO", "SEPARADOR", "CAJA"]].to_string(index=False)
        )

    both_qty = df[(df["SEPARADOR_INT"] > 0) & (df["CAJA_INT"] > 0)].copy()
    if not both_qty.empty:
        raise ValueError(
            "Hay filas donde SEPARADOR y CAJA tienen cantidad al mismo tiempo.\n\n"
            + both_qty[["CLAVE", "NOMBRE_PRODUCTO", "SEPARADOR", "CAJA"]].to_string(index=False)
        )

    df["TIPO_CORRUGADO"] = np.where(df["SEPARADOR_INT"] > 0, "SEPARADOR", "CAJA")
    df["CANTIDAD"] = np.where(df["SEPARADOR_INT"] > 0, df["SEPARADOR_INT"], df["CAJA_INT"])
    df = df[df["CANTIDAD"] > 0].copy()

    movements_df = df[["CLAVE", "NOMBRE_PRODUCTO", "TIPO_CORRUGADO", "CANTIDAD"]].copy()
    movements_df = movements_df.rename(columns={"CLAVE": "CLAVE_PRODUCTO"})
    movements_df["NOMBRE_ALMACEN"] = NOMBRE_ALMACEN
    movements_df = movements_df[["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "TIPO_CORRUGADO", "NOMBRE_ALMACEN", "CANTIDAD"]]

    summary_df = pd.DataFrame(
        {
            "metric": [
                "filas_validas_excel",
                "movimientos_generados_txt",
                "cantidad_total",
                "cantidad_separador",
                "cantidad_caja",
                "cantidad_almacen_corrugado",
            ],
            "value": [
                len(df),
                len(movements_df),
                int(df["CANTIDAD"].sum()) if not df.empty else 0,
                int(df.loc[df["TIPO_CORRUGADO"] == "SEPARADOR", "CANTIDAD"].sum()) if not df.empty else 0,
                int(df.loc[df["TIPO_CORRUGADO"] == "CAJA", "CANTIDAD"].sum()) if not df.empty else 0,
                int(movements_df["CANTIDAD"].sum()) if not movements_df.empty else 0,
            ],
        }
    )

    return ProcessResult(
        raw_df=raw_df,
        normalized_df=df,
        movements_df=movements_df,
        summary_df=summary_df,
        suggested_date=None,
        process_name="salida_corrugado",
    )
