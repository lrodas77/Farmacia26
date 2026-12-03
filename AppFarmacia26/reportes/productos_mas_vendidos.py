"""Reporte: Productos más vendidos en un rango de fechas.

Solo considera ventas **aprobadas** (estado ``A``); las ventas en revisión o
anuladas no representan una venta efectiva.
"""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from database import DatabaseError
from ui import MUTED, moneda, panel, snack, tabla

from .comun import aviso, fila_rango, leer_rango, rango_controles, resumen

TITULO = "Productos más vendidos"
SUBTITULO = (
    "Ranking de productos por cantidad e importe vendido. "
    "Incluye únicamente ventas aprobadas dentro del rango de fechas."
)
ICONO = ft.Icons.TRENDING_UP
RESUMEN_CORTO = "Ranking por cantidad vendida"

SQL = (
    "SELECT p.codigo, p.nombre, "
    "SUM(d.cantidad) AS cantidad, "
    "SUM(d.subimporte) AS total, "
    "COUNT(DISTINCT v.idventa) AS documentos "
    "FROM dbo.venta v "
    "INNER JOIN dbo.ventadetalle d ON d.idventa = v.idventa "
    "INNER JOIN dbo.producto p ON p.idproducto = d.idproducto "
    "WHERE v.estado = 'A' AND v.fechav >= ? AND v.fechav <= ? "
    "GROUP BY p.codigo, p.nombre "
    "ORDER BY cantidad DESC, total DESC"
)


def construir_vista(app: AppState) -> ft.Control:
    desde, hasta = rango_controles()
    salida = ft.Column(spacing=10)

    def generar(_: Any = None) -> None:
        rango = leer_rango(app, desde, hasta)
        if rango is None:
            return
        try:
            filas = app.db.fetchall(SQL, rango)
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)
            return

        total_unidades = sum(int(f["cantidad"] or 0) for f in filas)
        total_importe = sum(float(f["total"] or 0) for f in filas)
        datos = [
            [
                posicion,
                f["codigo"],
                f["nombre"],
                int(f["cantidad"] or 0),
                moneda(f["total"]),
                int(f["documentos"] or 0),
            ]
            for posicion, f in enumerate(filas, start=1)
        ]

        controles: list[ft.Control] = [
            resumen(
                [
                    ("Productos distintos", len(filas)),
                    ("Unidades vendidas", total_unidades),
                    ("Importe vendido", moneda(total_importe)),
                ]
            )
        ]
        if not filas:
            controles.append(
                aviso("No hay ventas aprobadas en el rango de fechas seleccionado.")
            )
        controles.append(
            tabla(
                ["#", "Código", "Producto", "Cantidad", "Importe", "Ventas"],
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
                fila_rango(desde, hasta, generar),
                salida,
            ],
            spacing=10,
        ),
    )
