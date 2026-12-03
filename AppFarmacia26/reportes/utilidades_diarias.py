"""Reporte: Utilidades diarias en un rango de fechas.

La utilidad se calcula como ingreso por ventas aprobadas menos el costo
estimado de lo vendido. El costo unitario se toma del costo promedio de los
lotes del producto; si el producto no tiene lotes, se usa su precio de venta
dividido por el margen de negocio (25 %).
"""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from database import DatabaseError
from ui import MUTED, fecha, moneda, panel, snack, tabla

from .comun import aviso, fila_rango, leer_rango, rango_controles, resumen

TITULO = "Utilidades diarias"
SUBTITULO = (
    "Ingresos, costo estimado y utilidad por día. "
    "Solo ventas aprobadas; el costo se estima con el costo promedio de los lotes."
)
ICONO = ft.Icons.ATTACH_MONEY
RESUMEN_CORTO = "Ingresos, costo y utilidad por día"

SQL = (
    "SELECT CAST(v.fechav AS date) AS dia, "
    "COUNT(DISTINCT v.idventa) AS documentos, "
    "SUM(d.subimporte) AS ingreso, "
    "SUM(d.cantidad * COALESCE(c.costo, p.precioU / 1.25, 0)) AS costo, "
    "SUM(d.subimporte) - "
    "SUM(d.cantidad * COALESCE(c.costo, p.precioU / 1.25, 0)) AS utilidad "
    "FROM dbo.venta v "
    "INNER JOIN dbo.ventadetalle d ON d.idventa = v.idventa "
    "INNER JOIN dbo.producto p ON p.idproducto = d.idproducto "
    "LEFT JOIN (SELECT idproducto, AVG(costou) AS costo "
    "           FROM dbo.lote GROUP BY idproducto) c "
    "       ON c.idproducto = d.idproducto "
    "WHERE v.estado = 'A' AND v.fechav >= ? AND v.fechav <= ? "
    "GROUP BY CAST(v.fechav AS date) "
    "ORDER BY dia"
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

        total_ingreso = sum(float(f["ingreso"] or 0) for f in filas)
        total_costo = sum(float(f["costo"] or 0) for f in filas)
        total_utilidad = total_ingreso - total_costo
        datos = []
        for f in filas:
            ingreso = float(f["ingreso"] or 0)
            utilidad = float(f["utilidad"] or 0)
            margen = (utilidad / ingreso * 100) if ingreso else 0.0
            datos.append(
                [
                    fecha(f["dia"]),
                    int(f["documentos"] or 0),
                    moneda(ingreso),
                    moneda(f["costo"]),
                    moneda(utilidad),
                    f"{margen:,.1f} %",
                ]
            )

        controles: list[ft.Control] = [
            resumen(
                [
                    ("Días con ventas", len(filas)),
                    ("Ingresos", moneda(total_ingreso)),
                    ("Costo estimado", moneda(total_costo)),
                    ("Utilidad", moneda(total_utilidad)),
                ]
            )
        ]
        if not filas:
            controles.append(
                aviso("No hay ventas aprobadas en el rango de fechas seleccionado.")
            )
        controles.append(
            tabla(
                ["Fecha", "Ventas", "Ingreso", "Costo", "Utilidad", "Margen"],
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
