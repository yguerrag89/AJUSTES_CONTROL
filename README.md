# Generador TXT para almacén

App en Streamlit para convertir dos tipos de archivos Excel en TXT con el formato requerido por el sistema y generar un PDF operativo de recepción para impresión y firma manual.

## Procesos incluidos

### 1) Entrada de producción
Convierte un Excel con columnas como:
- CLAVE
- NOMBRE DEL PRODUCTO
- PIEZAS
- CAJAS
- ALMACEN Y/O PEDIDO (SERIE Y FOLIO)
- FECHA
- HORA
- AP
- PT
- General

Reglas:
- valida que `AP + PT + General = PIEZAS`
- genera una línea `P` por cada almacén con cantidad mayor que cero
- usa estos almacenes:
  - AP -> APROVISIONAMIENTO
  - PT -> ALMACEN PT
  - General -> ALMACEN GENERAL
- genera un PDF con 3 páginas fijas para firma:
  - APROVISIONAMIENTO
  - ALMACEN PT
  - ALMACEN GENERAL

### 2) Salida de corrugado
Convierte un Excel con columnas como:
- CLAVE
- NOMBRE DEL CORRUGADO
- SEPARADOR
- CAJA

Reglas:
- la cantidad sale de `SEPARADOR` o de `CAJA`
- no deben venir ambas columnas con cantidad positiva al mismo tiempo
- el TXT se envía a `ALMACEN CORRUGADO`
- el PDF de recepción se imprime con el destino visible `EMPAQUES`

## Qué genera
Por cada proceso la app genera:
- un **TXT** en codificación `latin-1`
- un **PDF de recepción** listo para imprimir, anotar observaciones y recolectar firmas a mano

## Cómo correr la app

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

### macOS / Linux

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Notas
- El PDF ya no incluye una columna para capturar cantidades recibidas a mano.
- El PDF sí rellena automáticamente:
  - Total de partidas
  - Total de piezas documento
- El campo **Total de piezas recibidas** queda en blanco para captura manual si hubo variaciones.
- Las variaciones deben anotarse en **Observaciones**.
