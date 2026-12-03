"""Utilidades compartidas por los reportes del sistema.

Cada reporte vive en su propio archivo dentro de esta carpeta y expone
``TITULO``, ``SUBTITULO``, ``ICONO`` y ``construir_vista(app)``. Este módulo
concentra el rango de fechas, los avisos y los bloques de resumen para que
todos los reportes se vean y se comporten igual.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Sequence

import flet as ft

from app_state import AppState
from ui import (
    MUTED,
    PRIMARY,
    boton,
    campo,
    moneda,
    snack,
)

DATE_FORMAT = "AAAA-MM-DD"


def hoy() -> date:
    return date.today()


def hace_dias(dias: int) -> date:
    return date.today() - timedelta(days=dias)


def rango_controles(
    desde: date | None = None,
    hasta: date | None = None,
) -> tuple[ft.TextField, ft.TextField]:
    """Crea los campos *Desde fecha* y *Hasta fecha* con valores por defecto."""
    return (
        campo("Desde fecha", value=(desde or hace_dias(30)).isoformat(), ancho=165),
        campo("Hasta fecha", value=(hasta or hoy()).isoformat(), ancho=165),
    )


def leer_rango(
    app: AppState,
    desde: ft.TextField,
    hasta: ft.TextField,
) -> tuple[str, str] | None:
    """Valida las fechas y las devuelve en formato ISO para SQL Server."""
    try:
        fecha_desde = date.fromisoformat((desde.value or "").strip())
        fecha_hasta = date.fromisoformat((hasta.value or "").strip())
    except ValueError:
        snack(app.page, f"Use fechas válidas en formato {DATE_FORMAT}", error=True)
        return None
    if fecha_desde > fecha_hasta:
        snack(
            app.page,
            "La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'",
            error=True,
        )
        return None
    return fecha_desde.isoformat(), fecha_hasta.isoformat()


def fila_rango(
    desde: ft.TextField,
    hasta: ft.TextField,
    on_generar: Any,
    extra: Sequence[ft.Control] | None = None,
) -> ft.Row:
    """Fila con el rango de fechas y el botón para generar el reporte."""
    controles: list[ft.Control] = [
        desde,
        hasta,
        boton("Generar reporte", ft.Icons.SEARCH, on_generar),
    ]
    if extra:
        controles.extend(extra)
    return ft.Row(controles, wrap=True, spacing=8, run_spacing=8)


def dato(etiqueta: str, valor: Any, color: Any = PRIMARY) -> ft.Control:
    """Pequeña tarjeta con una etiqueta y un valor de resumen."""
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(etiqueta, size=10, color=MUTED),
                ft.Text(str(valor), size=15, weight=ft.FontWeight.BOLD, color=color),
            ],
            spacing=0,
        ),
        bgcolor=ft.Colors.BLUE_50,
        border_radius=8,
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
    )


def resumen(pares: Sequence[tuple[str, Any]]) -> ft.Control:
    """Fila de tarjetas de resumen (etiqueta, valor)."""
    return ft.Row(
        [dato(etiqueta, valor) for etiqueta, valor in pares],
        wrap=True,
        spacing=8,
        run_spacing=8,
    )


def aviso(texto: str) -> ft.Control:
    """Mensaje neutro para reportes sin resultados."""
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.INFO_OUTLINE, color=MUTED, size=18),
                ft.Text(texto, size=12, color=MUTED),
            ],
            spacing=8,
        ),
        padding=ft.Padding.symmetric(vertical=4),
    )


def importe(valor: Any) -> str:
    return moneda(valor)
