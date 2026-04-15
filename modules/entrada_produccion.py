from __future__ import annotations

import numpy as np
import pandas as pd

from core.common import (
    ProcessResult,
    find_col_contains,
    find_col_exact,
    normalize_sku_series,
    parse_first_valid_date,
    safe_read_excel,
    to_int_clean,
)

MAPEO_ALMACENES: dict[str, str] = {
    "AP": "APROVISIONAMIENTO",
    "PT": "ALMACEN PT",
    "GENERAL": "ALMACEN GENERAL",
}



def process_entrada_produccion(file_bytes: bytes, sheet_name: int | str = 0) -> ProcessResult:
    raw_df = safe_read_excel(file_bytes, sheet_name=sheet_name)
    df = raw_df.copy()

    col_clave = find_col_exact(df, "CLAVE")
    col_nombre = find_col_contains(df, "NOMBRE DEL PRODUCTO")
    col_piezas = find_col_exact(df, "PIEZAS")
    col_fecha = find_col_exact(df, "FECHA")
    col_ap = find_col_exact(df, "AP")
    col_pt = find_col_exact(df, "PT")
    col_general = find_col_exact(df, "General")

    missing: list[str] = []
    if not col_clave:
        missing.append("CLAVE")
    if not col_piezas:
        missing.append("PIEZAS")
    if not col_fecha:
        missing.append("FECHA")
    if not col_ap:
        missing.append("AP")
    if not col_pt:
        missing.append("PT")
    if not col_general:
        missing.append("General")

    if missing:
        raise ValueError(
            "Faltan columnas requeridas en el Excel: "
            f"{missing}. Columnas detectadas: {raw_df.columns.tolist()}"
        )

    rename_map = {
        col_clave: "CLAVE",
        col_piezas: "PIEZAS",
        col_fecha: "FECHA",
        col_ap: "AP",
        col_pt: "PT",
        col_general: "GENERAL",
    }
    if col_nombre:
        rename_map[col_nombre] = "NOMBRE_PRODUCTO"

    df = df.rename(columns=rename_map)

    if "NOMBRE_PRODUCTO" not in df.columns:
        df["NOMBRE_PRODUCTO"] = ""

    df["CLAVE"] = normalize_sku_series(df["CLAVE"])
    df["NOMBRE_PRODUCTO"] = df["NOMBRE_PRODUCTO"].fillna("").astype(str).str.strip()
    df["PIEZAS"] = pd.to_numeric(df["PIEZAS"], errors="coerce").fillna(0)
    for col in ["AP", "PT", "GENERAL"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df = df[df["CLAVE"].notna()].copy()
    df["CLAVE"] = df["CLAVE"].astype(str).str.strip()
    df = df[~df["CLAVE"].isin(["", "nan", "None"])].copy()

    df["SUMA_ALMACENES"] = df["AP"] + df["PT"] + df["GENERAL"]
    df["DIF_VALIDACION"] = df["SUMA_ALMACENES"] - df["PIEZAS"]

    errors_df = df[~np.isclose(df["DIF_VALIDACION"], 0)].copy()
    if not errors_df.empty:
        cols_show = [
            "CLAVE",
            "NOMBRE_PRODUCTO",
            "PIEZAS",
            "AP",
            "PT",
            "GENERAL",
            "SUMA_ALMACENES",
            "DIF_VALIDACION",
        ]
        cols_show = [col for col in cols_show if col in errors_df.columns]
        raise ValueError(
            "Hay filas donde AP + PT + GENERAL no coincide con PIEZAS.\n\n"
            + errors_df[cols_show].to_string(index=False)
        )

    movements: list[dict[str, object]] = []
    for _, row in df.iterrows():
        clave = str(row["CLAVE"]).strip()
        nombre_producto = str(row.get("NOMBRE_PRODUCTO", "")).strip()
        for origin_col, warehouse_name in [
            ("AP", MAPEO_ALMACENES["AP"]),
            ("PT", MAPEO_ALMACENES["PT"]),
            ("GENERAL", MAPEO_ALMACENES["GENERAL"]),
        ]:
            qty = to_int_clean(row[origin_col])
            if qty > 0:
                movements.append(
                    {
                        "CLAVE_PRODUCTO": clave,
                        "NOMBRE_PRODUCTO": nombre_producto,
                        "NOMBRE_ALMACEN": warehouse_name,
                        "CANTIDAD": qty,
                        "FECHA": row["FECHA"],
                    }
                )

    movements_df = pd.DataFrame(movements)
    if movements_df.empty:
        movements_df = pd.DataFrame(
            columns=["CLAVE_PRODUCTO", "NOMBRE_PRODUCTO", "NOMBRE_ALMACEN", "CANTIDAD", "FECHA"]
        )

    suggested_date = parse_first_valid_date(df["FECHA"])

    warehouse_summary = (
        movements_df.groupby("NOMBRE_ALMACEN", dropna=False, as_index=False)["CANTIDAD"].sum()
        if not movements_df.empty
        else pd.DataFrame(columns=["NOMBRE_ALMACEN", "CANTIDAD"])
    )

    summary_df = pd.DataFrame(
        {
            "metric": [
                "filas_validas_excel",
                "movimientos_generados_txt",
                "piezas_totales_excel",
                "total_ap",
                "total_pt",
                "total_general",
            ],
            "value": [
                len(df),
                len(movements_df),
                int(df["PIEZAS"].sum()) if not df.empty else 0,
                int(df["AP"].sum()) if not df.empty else 0,
                int(df["PT"].sum()) if not df.empty else 0,
                int(df["GENERAL"].sum()) if not df.empty else 0,
            ],
        }
    )

    if not warehouse_summary.empty:
        warehouse_summary = warehouse_summary.rename(columns={"NOMBRE_ALMACEN": "metric", "CANTIDAD": "value"})
        warehouse_summary["metric"] = "cantidad_" + warehouse_summary["metric"].str.lower().str.replace(" ", "_", regex=False)
        summary_df = pd.concat([summary_df, warehouse_summary], ignore_index=True)

    return ProcessResult(
        raw_df=raw_df,
        normalized_df=df,
        movements_df=movements_df,
        summary_df=summary_df,
        suggested_date=suggested_date,
        process_name="entrada_produccion",
    )
