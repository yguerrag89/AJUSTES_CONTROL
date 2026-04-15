from __future__ import annotations

from datetime import date

import streamlit as st

from core.common import ProcessResult, dataframe_to_records_preview, format_file_date
from core.receipt_pdf_writer import ReceiptPdfConfig, build_receipt_pdf_bytes
from core.txt_writer import build_txt_bytes
from modules.entrada_produccion import process_entrada_produccion
from modules.salida_corrugado import process_salida_corrugado

st.set_page_config(
    page_title="Generador TXT Almacén",
    page_icon="📦",
    layout="wide",
)



def render_intro() -> None:
    st.title("📦 Generador de TXT para almacén")
    st.caption("Convierte archivos Excel operativos en TXT para carga al sistema y genera un PDF de recepción para impresión y firma.")

    with st.expander("Qué hace esta app", expanded=True):
        st.markdown(
            """
            - **Entrada de producción**: valida `AP + PT + General = PIEZAS` y genera una línea `P` por almacén con cantidad positiva.
            - **Salida de corrugado**: toma la cantidad de `SEPARADOR` o `CAJA` y envía todo a `ALMACEN CORRUGADO` en el TXT.
            - En ambos casos puedes descargar:
              - el **TXT** final,
              - y un **PDF de recepción** listo para imprimir y recolectar firmas a mano.
            """
        )



def render_result(
    result: ProcessResult,
    fecha_documento: date,
    serie_documento: str,
    numero_documento: int,
    nombre_documento: str,
    txt_filename_base: str,
    pdf_filename_base: str,
) -> None:
    st.success("Archivo procesado correctamente.")

    c1, c2, c3 = st.columns(3)
    summary_map = dict(zip(result.summary_df["metric"], result.summary_df["value"]))
    c1.metric("Filas válidas", int(summary_map.get("filas_validas_excel", 0)))
    c2.metric("Movimientos TXT", int(summary_map.get("movimientos_generados_txt", 0)))
    total_metric = (
        summary_map.get("piezas_totales_excel")
        if "piezas_totales_excel" in summary_map
        else summary_map.get("cantidad_total", 0)
    )
    c3.metric("Cantidad total", int(total_metric))

    st.subheader("Resumen")
    st.dataframe(result.summary_df, use_container_width=True, hide_index=True)

    st.subheader("Vista previa del Excel original")
    st.dataframe(dataframe_to_records_preview(result.raw_df, 50), use_container_width=True)

    st.subheader("Vista previa de movimientos TXT")
    st.dataframe(dataframe_to_records_preview(result.movements_df, 200), use_container_width=True)

    txt_bytes = build_txt_bytes(
        movements_df=result.movements_df,
        serie=serie_documento,
        numero=numero_documento,
        doc_name=nombre_documento,
        fecha_documento=fecha_documento,
    )

    pdf_bytes = build_receipt_pdf_bytes(
        movements_df=result.movements_df,
        config=ReceiptPdfConfig(
            process_name=result.process_name,
            fecha_documento=fecha_documento,
            serie_documento=serie_documento,
            numero_documento=numero_documento,
            nombre_documento=nombre_documento,
        ),
    )

    d1, d2 = st.columns(2)
    d1.download_button(
        label="⬇️ Descargar TXT",
        data=txt_bytes,
        file_name=f"{txt_filename_base}_{format_file_date(fecha_documento)}.txt",
        mime="text/plain",
        use_container_width=True,
    )
    d2.download_button(
        label="⬇️ Descargar formato PDF para firma",
        data=pdf_bytes,
        file_name=f"{pdf_filename_base}_{format_file_date(fecha_documento)}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )



def tab_entrada_produccion() -> None:
    st.header("Entrada de producción")
    uploaded = st.file_uploader(
        "Sube el Excel de entrada de producción",
        type=["xlsx", "xls"],
        key="entrada_uploader",
        help="Debe incluir CLAVE, PIEZAS, FECHA, AP, PT y General.",
    )

    col1, col2, col3, col4 = st.columns(4)
    serie_documento = col1.text_input("Serie documento", value="", key="entrada_serie")
    numero_documento = col2.number_input("Número documento", min_value=0, value=0, step=1, key="entrada_num")
    nombre_documento = col3.text_input(
        "Nombre documento",
        value="AJUSTE ENTRADA (AUTO)",
        key="entrada_nombre",
    )
    usar_fecha_excel = col4.checkbox("Usar primera fecha del Excel", value=True, key="entrada_use_excel_date")

    if uploaded is None:
        st.info("Carga un archivo para comenzar.")
        return

    file_bytes = uploaded.getvalue()

    try:
        result = process_entrada_produccion(file_bytes)
    except Exception as exc:
        st.error(f"No fue posible procesar el archivo: {exc}")
        return

    suggested_date = result.suggested_date.date() if result.suggested_date is not None else date.today()
    fecha_default = suggested_date if usar_fecha_excel else date.today()
    fecha_documento = st.date_input(
        "Fecha del documento",
        value=fecha_default,
        key="entrada_fecha_doc",
    )

    render_result(
        result=result,
        fecha_documento=fecha_documento,
        serie_documento=serie_documento,
        numero_documento=int(numero_documento),
        nombre_documento=nombre_documento,
        txt_filename_base="entrada_produccion",
        pdf_filename_base="formato_recepcion_entrada_produccion",
    )



def tab_salida_corrugado() -> None:
    st.header("Salida de corrugado")
    uploaded = st.file_uploader(
        "Sube el Excel de salida de corrugado",
        type=["xlsx", "xls"],
        key="corrugado_uploader",
        help="Debe incluir CLAVE, NOMBRE DEL CORRUGADO, SEPARADOR y CAJA.",
    )

    col1, col2, col3, col4 = st.columns(4)
    serie_documento = col1.text_input("Serie documento", value="", key="corrugado_serie")
    numero_documento = col2.number_input("Número documento", min_value=0, value=0, step=1, key="corrugado_num")
    nombre_documento = col3.text_input(
        "Nombre documento",
        value="AJUSTE ENTRADA (AUTO)",
        key="corrugado_nombre",
    )
    fecha_documento = col4.date_input("Fecha del documento", value=date.today(), key="corrugado_fecha_doc")

    if uploaded is None:
        st.info("Carga un archivo para comenzar.")
        return

    file_bytes = uploaded.getvalue()

    try:
        result = process_salida_corrugado(file_bytes)
    except Exception as exc:
        st.error(f"No fue posible procesar el archivo: {exc}")
        return

    render_result(
        result=result,
        fecha_documento=fecha_documento,
        serie_documento=serie_documento,
        numero_documento=int(numero_documento),
        nombre_documento=nombre_documento,
        txt_filename_base="salida_corrugado",
        pdf_filename_base="formato_recepcion_corrugado",
    )



def main() -> None:
    render_intro()
    tab1, tab2 = st.tabs(["Entrada de producción", "Salida de corrugado"])
    with tab1:
        tab_entrada_produccion()
    with tab2:
        tab_salida_corrugado()



if __name__ == "__main__":
    main()
