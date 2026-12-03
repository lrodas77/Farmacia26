"""Inicializa el esquema de Farmacia26 en una base SQL Server ya existente.

Sirve tanto para la base local como para la base remota de somee.com. La
conexión se toma de las variables de entorno ``FARMACIA_DB_*`` (ver
``AppFarmacia26/config.py``).

Ejemplos
--------
Local (autenticación integrada de Windows)::

    python scripts/inicializar_bd.py --datos-demo

Remota (somee / Render)::

    $env:FARMACIA_DB_SERVER="farmacia26.mssql.somee.com"
    $env:FARMACIA_DB_NAME="farmacia26"
    $env:FARMACIA_DB_USER="usuario"
    $env:FARMACIA_DB_PASSWORD="clave"
    $env:FARMACIA_DB_ENCRYPT="yes"
    python scripts/inicializar_bd.py --datos-demo

El script divide los ``.sql`` por lotes ``GO`` y omite las sentencias que no
aplican a una base ya creada (``USE``, ``CREATE DATABASE`` y ``sp_configure``).
Si la base ya tiene tablas no vuelve a crearlas; solo garantiza el usuario
``admin`` y, si se pide, los datos de demostración.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pyodbc

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "AppFarmacia26"))

from config import connection_string  # noqa: E402

SCRIPTS = [
    "1-creaciontablas.sql",
    "2-restricciones.SQL",
    "3-procedimientos.sql",
    "4-Negocio.sql",
    "7-CargaMaxiva.sql",
]

# Sentencias que solo tienen sentido al crear la base desde cero o que
# requieren permisos de administrador del servidor.
OMITIR = re.compile(
    r"^\s*(?:USE\s+[\w\[\]]+|CREATE\s+DATABASE\b|ALTER\s+DATABASE\b)",
    re.IGNORECASE,
)


def dividir_lotes(texto: str) -> list[str]:
    """Divide un script por sus separadores ``GO``."""
    lotes: list[str] = []
    actual: list[str] = []
    for linea in texto.splitlines():
        if linea.strip().upper() == "GO":
            lotes.append("\n".join(actual).strip())
            actual = []
        else:
            actual.append(linea)
    if any(linea.strip() for linea in actual):
        lotes.append("\n".join(actual).strip())
    return [lote for lote in lotes if lote]


def ejecutar_script(conn: pyodbc.Connection, ruta: Path, verbose: bool = False) -> int:
    """Ejecuta un archivo .sql y devuelve cuántos lotes aplicó."""
    cur = conn.cursor()
    aplicados = 0
    for lote in dividir_lotes(ruta.read_text(encoding="utf-8-sig")):
        if OMITIR.match(lote) or "sp_configure" in lote.lower():
            continue
        try:
            cur.execute(lote)
            while cur.nextset():
                pass
            aplicados += 1
            if verbose:
                print(f"    lote {aplicados}: OK")
        except pyodbc.Error as exc:
            print(f"\nERROR en {ruta.name}, lote {aplicados + 1}:")
            print(lote[:500])
            raise
    cur.close()
    return aplicados


def recrear_programabilidad(conn: pyodbc.Connection) -> None:
    """Elimina SPs y triggers de dbo para poder recrearlos sin errores.

    Solo toca objetos de código: no modifica datos ni tablas.
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT QUOTENAME(SCHEMA_NAME(schema_id)) + '.' + QUOTENAME(name) "
        "FROM sys.procedures WHERE schema_id = SCHEMA_ID('dbo') AND is_ms_shipped = 0"
    )
    procedimientos = [fila[0] for fila in cur.fetchall()]
    for nombre in procedimientos:
        cur.execute(f"DROP PROCEDURE {nombre}")

    cur.execute(
        "SELECT QUOTENAME(OBJECT_SCHEMA_NAME(parent_id)) + '.' + QUOTENAME(name) "
        "FROM sys.triggers WHERE parent_class = 1 AND is_ms_shipped = 0"
    )
    triggers = [fila[0] for fila in cur.fetchall()]
    for nombre in triggers:
        cur.execute(f"DROP TRIGGER {nombre}")

    if procedimientos or triggers:
        print(f"  - Eliminados {len(procedimientos)} procedimientos y {len(triggers)} triggers previos.")


def existe_admin(conn: pyodbc.Connection) -> bool:
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM dbo.usuario WHERE idusu = ?", ("admin",))
    return cur.fetchone() is not None


def sembrar_demo(conn: pyodbc.Connection) -> None:
    """Inserta las líneas y productos del script 5-inserciones (sin borrar)."""
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM dbo.linea")
    if cur.fetchone()[0] > 0:
        print("  - Ya existen líneas; no se siembran datos de demostración.")
        return

    lineas = ["Bago", "China", "Indu", "Terbol"]
    for nombre in lineas:
        cur.execute("INSERT INTO dbo.linea (nombre) VALUES (?)", (nombre,))
    ids = {}
    cur.execute("SELECT idlinea, nombre FROM dbo.linea")
    for idlinea, nombre in cur.fetchall():
        ids[nombre] = idlinea

    productos = [
        ("PA_001", "Paracetamol tableta 500 mg", 0, 1, "Paracetamol", "China"),
        ("PA_002", "Ibuprofeno Tab 600 mg", 0, 1, "Ibuprofeno", "Bago"),
        ("CAP_003", "Refrianex", 0, 1, "Paracetamol,Antialergico", "Indu"),
        ("GOT_004", "Arocarbol", 0, 1, "Yerba natural,bicarbonato", "Terbol"),
    ]
    for codigo, nombre, stock, precio, composicion, linea in productos:
        cur.execute(
            "INSERT INTO dbo.producto (codigo, nombre, stock, precioU, composicion, idlinea) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (codigo, nombre, stock, precio, composicion, ids[linea]),
        )
    conn.commit()
    print(f"  - Sembrados {len(lineas)} líneas y {len(productos)} productos de demostración.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Inicializa la base de Farmacia26.")
    parser.add_argument("--datos-demo", action="store_true", help="Siembra líneas y productos de ejemplo.")
    parser.add_argument("--verbose", action="store_true", help="Muestra cada lote ejecutado.")
    args = parser.parse_args()

    cadena = connection_string()
    print("Conectando a SQL Server...")
    try:
        conn = pyodbc.connect(cadena, timeout=30, autocommit=True)
    except pyodbc.Error as exc:
        print(f"No se pudo conectar: {exc}")
        return 1

    try:
        cur = conn.cursor()
        cur.execute("SELECT DB_NAME(), @@VERSION")
        base, version = cur.fetchone()
        print(f"Base: {base}")
        print(f"Servidor: {version.splitlines()[0].strip()}")

        cur.execute(
            "SELECT COUNT(*) FROM sys.tables WHERE is_ms_shipped = 0 AND schema_id = SCHEMA_ID('dbo')"
        )
        tablas = cur.fetchone()[0]

        if tablas == 0:
            print("\nBase vacía: creando tablas y restricciones...")
            for nombre in SCRIPTS[:2]:
                ruta = RAIZ / nombre
                if not ruta.exists():
                    print(f"  ! No se encontró {ruta}")
                    return 1
                aplicados = ejecutar_script(conn, ruta, args.verbose)
                print(f"  - {nombre}: {aplicados} lotes aplicados")
        elif tablas < 8:
            print(
                f"\nLa base tiene solo {tablas} de 8 tablas: el esquema quedó incompleto. "
                "Elimina esas tablas y vuelve a ejecutar el script."
            )
            return 1
        else:
            print(f"\nLa base ya tiene {tablas} tablas; se conservan los datos.")

        print("\nRecreando procedimientos y triggers...")
        recrear_programabilidad(conn)
        for nombre in SCRIPTS[2:]:
            ruta = RAIZ / nombre
            if not ruta.exists():
                print(f"  ! No se encontró {ruta}")
                return 1
            aplicados = ejecutar_script(conn, ruta, args.verbose)
            print(f"  - {nombre}: {aplicados} lotes aplicados")

        if not existe_admin(conn):
            print("\nCreando usuario admin...")
            conn.cursor().execute(
                "EXEC dbo.sp_InsertarUsuario ?, ?, ?, ?", ("admin", "Administrador", "admin", "A")
            )
            print("  - Usuario admin creado (admin / admin).")
        else:
            print("\nEl usuario admin ya existe.")

        if args.datos_demo:
            print("\nDatos de demostración:")
            sembrar_demo(conn)

        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM sys.tables WHERE is_ms_shipped = 0")
        print(f"\nTablas: {cur.fetchone()[0]}")
        cur.execute("SELECT COUNT(*) FROM sys.procedures WHERE schema_id = SCHEMA_ID('dbo')")
        print(f"Procedimientos: {cur.fetchone()[0]}")
        cur.execute("SELECT COUNT(*) FROM sys.triggers WHERE parent_class = 1")
        print(f"Triggers: {cur.fetchone()[0]}")
        print("\nInicialización completada.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
