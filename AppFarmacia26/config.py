"""Configuración central de la aplicación Farmacia26.

La conexión se puede ajustar sin tocar el código mediante variables de entorno:

    FARMACIA_DB_SERVER   (por defecto: localhost)
    FARMACIA_DB_NAME     (por defecto: FARMACIA26)
    FARMACIA_DB_USER     (por defecto: vacío -> autenticación integrada de Windows)
    FARMACIA_DB_PASSWORD (por defecto: cadena vacía)
    FARMACIA_DB_DRIVER   (por defecto: ODBC Driver 18 for SQL Server)
    FARMACIA_DB_ENCRYPT  (por defecto: no; usar "yes" en servidores remotos)
    FARMACIA_DB_TRUST_CERT (por defecto: yes)
    FARMACIA_DB_TIMEOUT  (por defecto: 30 segundos)
"""

from __future__ import annotations

import os

# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------
DB_SERVER = os.getenv("FARMACIA_DB_SERVER", "localhost")
DB_NAME = os.getenv("FARMACIA_DB_NAME", "FARMACIA26")
DB_USER = os.getenv("FARMACIA_DB_USER", "")
DB_PASSWORD = os.getenv("FARMACIA_DB_PASSWORD", "")
DB_DRIVER = os.getenv("FARMACIA_DB_DRIVER", "ODBC Driver 18 for SQL Server")
DB_ENCRYPT = os.getenv("FARMACIA_DB_ENCRYPT", "no")
DB_TRUST_CERT = os.getenv("FARMACIA_DB_TRUST_CERT", "yes")


def _bool_si_no(valor: str) -> str:
    """Normaliza un valor de entorno al formato sí/no que espera ODBC."""
    return "yes" if str(valor).strip().lower() in {"1", "true", "yes", "si", "sí"} else "no"


DB_TIMEOUT = int(os.getenv("FARMACIA_DB_TIMEOUT", "10"))


def connection_string() -> str:
    """Devuelve la cadena de conexión ODBC para SQL Server."""
    partes = [
        f"DRIVER={{{DB_DRIVER}}}",
        f"SERVER={DB_SERVER}",
        f"DATABASE={DB_NAME}",
        f"Encrypt={_bool_si_no(DB_ENCRYPT)}",
        f"TrustServerCertificate={_bool_si_no(DB_TRUST_CERT)}",
        f"Connection Timeout={DB_TIMEOUT}",
    ]
    if DB_USER.strip():
        partes += [f"UID={DB_USER}", f"PWD={DB_PASSWORD}"]
    else:
        partes.append("Trusted_Connection=yes")
    return ";".join(partes) + ";"


# ---------------------------------------------------------------------------
# Constantes de la aplicación
# ---------------------------------------------------------------------------
ESTADOS = {
    "R": "Revisión",
    "A": "Aprobado",
    "X": "Anulado",
}

ESTADO_USUARIO = {
    "A": "Activo",
    "X": "Inactivo",
}

COLOR_ESTADO = {
    "R": "orange700",
    "A": "green700",
    "X": "red700",
}

APP_TITLE = "Farmacia26 · Gestión integral"
APP_VERSION = "1.0"

# Umbral para avisos de stock bajo en el dashboard.
STOCK_MINIMO = 5
DIAS_VENCIMIENTO = 30
