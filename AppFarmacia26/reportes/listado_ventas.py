"""Reporte: Listado de ventas en un rango de fechas."""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from database import DatabaseError
from ui import MUTED, chip_estado, fecha, moneda, panel, snack, tabla

from .comun import aviso, fila_rango, leer_rango, rango_controles, resumen

TITULO = "Listado de ventas"
SUBTITULO = "Ventas registradas en el rango de fechas, con su estado y usuario."
ICONO = ft.Icons.POINT_OF_SALE
RESUMEN_CORTO = "Ventas por fecha, estado e importe"

SQL = (
    "SELECT v.idventa, v.fechav, u.nombre AS usuario, v.importe, v.estado "
    "FROM dbo.venta v "
    "INNER JOIN dbo.usuario u ON u.idusu = v.idusu "
    "WHERE v.fechav >= ? AND v.fechav <= ? "
    "ORDER BY v.fechav DESC, v.idventa DESC"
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

        total = sum(float(f["importe"] or 0) for f in filas)
        aprobadas = sum(1 for f in filas if (f["estado"] or "").strip() == "A")
        anuladas = sum(1 for f in filas if (f["estado"] or "").strip() == "X")
        datos = [
            [
                f["idventa"],
                fecha(f["fechav"]),
                f["usuario"],
                moneda(f["importe"]),
                chip_estado(f["estado"]),
            ]
            for f in filas
        ]

        controles: list[ft.Control] = [
            resumen(
                [
                    ("Documentos", len(filas)),
                    ("Importe total", moneda(total)),
                    ("Aprobadas", aprobadas),
                    ("Anuladas", anuladas),
                ]
            )
        ]
        if not filas:
            controles.append(aviso("No hay ventas en el rango de fechas seleccionado."))
        controles.append(
            tabla(
                ["N°", "Fecha", "Usuario", "Importe", "Estado"],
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
