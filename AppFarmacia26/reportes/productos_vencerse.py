"""Reporte: Productos a vencerse.

Muestra los lotes con stock disponible cuya fecha de vencimiento está dentro
de los próximos 30 días. También incluye los lotes ya vencidos que todavía
tienen stock, porque son los más urgentes de retirar.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import flet as ft

from app_state import AppState
from database import DatabaseError
from ui import DANGER, MUTED, WARNING, boton, fecha, moneda, panel, snack, tabla

from .comun import aviso, resumen

TITULO = "Productos a vencerse"
SUBTITULO = (
    "Lotes con stock disponible que vencen en los próximos 30 días "
    "(incluye los ya vencidos)."
)
ICONO = ft.Icons.EVENT_BUSY
RESUMEN_CORTO = "Lotes que vencen en 30 días"

DIAS_ALERTA = 30

SQL = (
    "SELECT l.idlote, p.codigo, p.nombre AS producto, l.fechav, l.stock, "
    "l.costou, DATEDIFF(day, CAST(GETDATE() AS date), l.fechav) AS dias "
    "FROM dbo.lote l "
    "INNER JOIN dbo.producto p ON p.idproducto = l.idproducto "
    "WHERE l.stock > 0 "
    "  AND l.fechav <= DATEADD(day, ?, CAST(GETDATE() AS date)) "
    "ORDER BY l.fechav, p.nombre"
)


def construir_vista(app: AppState) -> ft.Control:
    salida = ft.Column(spacing=10)

    def generar(_: Any = None) -> None:
        try:
            filas = app.db.fetchall(SQL, (DIAS_ALERTA,))
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)
            return

        hoy = date.today()
        productos: set[str] = set()
        unidades = 0
        valor = 0.0
        vencidos = 0
        datos = []
        for f in filas:
            stock = int(f["stock"] or 0)
            costo = float(f["costou"] or 0)
            dias = int(f["dias"] or 0)
            productos.add(str(f["codigo"]))
            unidades += stock
            valor += stock * costo
            if dias < 0:
                vencidos += 1
                estado = ft.Text(
                    f"Vencido ({abs(dias)} d)", size=12, color=DANGER, weight=ft.FontWeight.BOLD
                )
            elif dias == 0:
                estado = ft.Text(
                    "Vence hoy", size=12, color=DANGER, weight=ft.FontWeight.BOLD
                )
            elif dias <= 7:
                estado = ft.Text(
                    f"{dias} días", size=12, color=DANGER, weight=ft.FontWeight.BOLD
                )
            else:
                estado = ft.Text(f"{dias} días", size=12, color=WARNING)
            datos.append(
                [
                    f["idlote"],
                    f["codigo"],
                    f["producto"],
                    fecha(f["fechav"]),
                    estado,
                    stock,
                    moneda(costo),
                    moneda(stock * costo),
                ]
            )

        controles: list[ft.Control] = [
            resumen(
                [
                    ("Lotes por vencer", len(filas)),
                    ("Productos afectados", len(productos)),
                    ("Unidades en riesgo", unidades),
                    ("Valor estimado", moneda(valor)),
                    ("Ya vencidos", vencidos),
                ]
            )
        ]
        if not filas:
            controles.append(
                aviso(
                    f"No hay lotes con stock que venzan en los próximos {DIAS_ALERTA} días."
                )
            )
        controles.append(
            tabla(
                ["Lote", "Código", "Producto", "Vence", "Días", "Stock", "Costo", "Valor"],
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
