"""Lectura de archivos de productos y llamada al SP de carga masiva.

Formatos admitidos: Excel (.xlsx/.xls/.xlsm/.xlsb), CSV (.csv) y texto (.txt).
El archivo debe contener las columnas CODIGO, NOMBRE, STOCK, PRECIOU,
COMPOSICION e IDLINEA. El SP `sp_CargarProductosMasivos` inserta los registros
en `dbo.producto` en una sola transacción.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from database import Database

COLUMNAS = ("CODIGO", "NOMBRE", "STOCK", "PRECIOU", "COMPOSICION", "IDLINEA")


def _texto(valor: Any) -> str | None:
    """Convierte celdas de pandas a texto limpio o None."""
    # Importación diferida: pandas tarda ~1 s en cargar y solo se necesita
    # cuando el usuario abre la carga masiva, no al iniciar la aplicación.
    import pandas as pd

    if pd.isna(valor):
        return None
    if hasattr(valor, "item"):
        valor = valor.item()
    texto = str(valor).strip()
    return texto or None


def leer_productos(ruta: str | Path, hoja: str = "Productos") -> list[dict[str, str | None]]:
    """Lee el archivo seleccionado y devuelve una lista de productos."""
    import pandas as pd

    archivo = Path(ruta)
    if not archivo.is_file():
        raise ValueError(f"No se encontró el archivo: {archivo}")

    extension = archivo.suffix.lower()
    if extension in {".xlsx", ".xls", ".xlsm", ".xlsb"}:
        tabla = pd.read_excel(
            archivo,
            sheet_name=hoja or "Productos",
            engine="openpyxl",
            dtype=str,
        )
    elif extension in {".csv", ".txt"}:
        tabla = pd.read_csv(
            archivo, dtype=str, sep=None, engine="python", encoding="utf-8-sig"
        )
    else:
        raise ValueError("Formato no admitido. Use un archivo Excel, CSV o TXT.")

    tabla.columns = [str(columna).strip().upper() for columna in tabla.columns]
    if len(set(tabla.columns)) != len(tabla.columns):
        raise ValueError("El archivo tiene encabezados repetidos.")

    faltantes = [columna for columna in COLUMNAS if columna not in tabla.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas requeridas: {', '.join(faltantes)}")

    productos: list[dict[str, str | None]] = []
    for fila in tabla.loc[:, list(COLUMNAS)].to_dict(orient="records"):
        producto = {columna: _texto(fila[columna]) for columna in COLUMNAS}
        if any(valor is not None for valor in producto.values()):
            productos.append(producto)

    if not productos:
        raise ValueError("El archivo no contiene filas de productos.")

    return productos


def cargar_desde_archivo(db: Database, ruta: str | Path, hoja: str = "Productos") -> int:
    """Lee el archivo y carga su contenido en la base mediante el procedimiento."""
    productos = leer_productos(ruta, hoja)
    return db.cargar_productos_json(
        json.dumps(productos, ensure_ascii=False, allow_nan=False)
    )
