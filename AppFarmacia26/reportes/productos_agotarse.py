"""Reporte: Productos a agotarse.

Muestra los productos cuyo stock actual es menor a 10 unidades. El umbral se
puede ajustar con ``UMBRAL_STOCK``. No usa rango de fechas: es una foto del
inventario actual.
"""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from database import DatabaseError
from ui import DANGER, MUTED, SUCCESS, WARNING, boton, moneda, panel, snack, tabla

from .comun import aviso, resumen

TITULO = "Productos a agotarse"
SUBTITULO = "Productos con stock menor a 10 unidades. Ordenados de menor a mayor stock."
ICONO = ft.Icons.PRODUCTION_QUANTITY_LIMITS
RESUMEN_CORTO = "Stock menor a 10 unidades"

UMBRAL_STOCK = 10

SQL = (
    "SELECT p.codigo, p.nombre, ISNULL(p.stock, 0) AS stock, p.precioU, "
    "ISNULL(l.nombre, '') AS linea "
    "FROM dbo.producto p "
    "LEFT JOIN dbo.linea l ON l.idlinea = p.idlinea "
    "WHERE ISNULL(p.stock, 0) < ? "
    "ORDER BY p.stock ASC, p.nombre"
)


def construir_vista(app: AppState) -> ft.Control:
    salida = ft.Column(spacing=10)

    def generar(_: Any = None) -> None:
        try:
            filas = app.db.fetchall(SQL, (UMBRAL_STOCK,))
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)
            return

        total_unidades = sum(int(f["stock"] or 0) for f in filas)
        agotados = sum(1 for f in filas if int(f["stock"] or 0) <= 0)
        datos = []
        for f in filas:
            stock = int(f["stock"] or 0)
            if stock <= 0:
                color, texto = DANGER, "Agotado"
            elif stock < 5:
                color, texto = DANGER, str(stock)
            else:
                color, texto = WARNING, str(stock)
            datos.append(
                [
                    f["codigo"],
                    f["nombre"],
                    f["linea"],
                    ft.Text(texto, size=12, color=color, weight=ft.FontWeight.BOLD),
                    moneda(f["precioU"]),
                ]
            )

        controles: list[ft.Control] = [
            resumen(
                [
                    ("Productos listados", len(filas)),
                    ("Agotados", agotados),
                    ("Unidades disponibles", total_unidades),
                    ("Umbral", f"< {UMBRAL_STOCK}"),
                ]
            )
        ]
        if not filas:
            controles.append(
                aviso(f"No hay productos con stock menor a {UMBRAL_STOCK} unidades.")
            )
        controles.append(
            tabla(
                ["Código", "Producto", "Línea", "Stock", "Precio"],
                datos,
                alto=330,
            )
        )
        salida.controls = controles
        app.page.update()

    generar()

    return panel(
        TITULO,
        ft.Column(
            [
                ft.Text(SUBTITULO, size=11, color=MUTED),
                ft.Row(
                    [
                        boton("Actualizar", ft.Icons.REFRESH, generar, outlined=True),
                    ],
                    wrap=True,
                    spacing=8,
                ),
                salida,
            ],
            spacing=10,
        ),
    )
