"""Carga productos desde Excel, CSV o TXT a FARMACIA26.dbo.PRODUCTO.

Uso:
    python cargar_productos_excel.py productos_carga_masiva.xlsx
    python cargar_productos_excel.py productos_carga_masiva.csv --hoja Productos

La lógica de lectura está en AppFarmacia26/carga_masiva.py y la inserción la
realiza el procedimiento dbo.sp_CargarProductosMasivos (7-CargaMaxiva.sql).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "AppFarmacia26"))

from carga_masiva import cargar_desde_archivo  # noqa: E402
from database import Database  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Carga productos desde Excel/CSV/TXT a FARMACIA26.dbo.producto."
    )
    parser.add_argument("archivo", type=Path, help="Ruta del archivo a cargar")
    parser.add_argument(
        "--hoja", default="Productos", help="Nombre de la hoja de Excel (por defecto: Productos)"
    )
    argumentos = parser.parse_args()

    if not argumentos.archivo.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {argumentos.archivo}")

    cadena = os.getenv("FARMACIA_SQL_CONNECTION_STRING")
    db = Database(cadena) if cadena else Database()

    cantidad = cargar_desde_archivo(db, argumentos.archivo, argumentos.hoja)
    print(f"Productos cargados en FARMACIA26.dbo.producto: {cantidad}")


if __name__ == "__main__":
    main()
