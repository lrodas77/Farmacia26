"""Módulo: Reportes del sistema.

Presenta la lista de reportes disponibles y muestra el reporte seleccionado
en el panel derecho. Cada reporte vive en su propio archivo:

* ``productos_mas_vendidos.py`` — ranking de productos vendidos.
* ``listado_ventas.py`` — ventas por rango de fechas.
* ``listado_compras.py`` — compras por rango de fechas.
* ``utilidades_diarias.py`` — ingresos, costo y utilidad por día.
* ``productos_agotarse.py`` — productos con stock menor a 10.
* ``productos_vencerse.py`` — lotes con stock que vencen en 30 días.

Los cuatro primeros reportes se parametrizan con *Desde fecha* y *Hasta
fecha*; los dos últimos son una foto del inventario actual.
"""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from ui import MUTED, PRIMARY, panel, titulo

from . import (
    listado_compras,
    listado_ventas,
    productos_agotarse,
    productos_mas_vendidos,
    productos_vencerse,
    utilidades_diarias,
)

REPORTES = [
    productos_mas_vendidos,
    listado_ventas,
    listado_compras,
    utilidades_diarias,
    productos_agotarse,
    productos_vencerse,
]


def construir_vista(app: AppState) -> ft.Control:
    contenido = ft.Container(expand=True)
    lista = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, expand=True)
    actual: dict[str, Any] = {"reporte": REPORTES[0]}

    def item(reporte: Any, activo: bool) -> ft.Control:
        color = PRIMARY if activo else ft.Colors.BLUE_GREY_800
        return ft.Container(
            content=ft.Row(
                [
                    ft.Icon(reporte.ICONO, size=20, color=color),
                    ft.Column(
                        [
                            ft.Text(
                                reporte.TITULO,
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                color=color,
                            ),
                            ft.Text(reporte.RESUMEN_CORTO, size=10, color=MUTED),
                        ],
                        spacing=0,
                        expand=True,
                    ),
                ],
                spacing=10,
            ),
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            border_radius=8,
            bgcolor=ft.Colors.BLUE_50 if activo else ft.Colors.WHITE,
            on_click=lambda e, r=reporte: abrir(r),
            ink=True,
        )

    def abrir(reporte: Any) -> None:
        actual["reporte"] = reporte
        lista.controls = [item(r, r is reporte) for r in REPORTES]
        try:
            contenido.content = reporte.construir_vista(app)
        except Exception as exc:  # noqa: BLE001 - se muestra el error en pantalla
            import traceback

            traceback.print_exc()
            contenido.content = ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.RED_700, size=40),
                        ft.Text(
                            f"No se pudo generar el reporte: {exc}",
                            color=ft.Colors.RED_700,
                            size=13,
                            selectable=True,
                        ),
                    ],
                    spacing=10,
                ),
                padding=24,
            )
        app.page.update()

    lista.controls = [item(r, r is actual["reporte"]) for r in REPORTES]

    lateral = ft.Container(
        content=panel("Reportes disponibles", lista, expand=True),
        width=340,
    )

    abrir(actual["reporte"])

    return ft.Column(
        [
            titulo(
                "Reportes del sistema",
                "Ventas, compras, utilidades e inventario en un solo lugar",
                ft.Icons.ASSESSMENT,
            ),
            ft.Row([lateral, contenido], expand=True, spacing=14),
        ],
        expand=True,
        spacing=12,
    )
