"""Dashboard principal con las operaciones más importantes del día."""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from config import DIAS_VENCIMIENTO, STOCK_MINIMO
from ui import (
    boton,
    chip_estado,
    fecha,
    moneda,
    panel,
    snack,
    tabla,
    titulo,
)


def construir_vista(app: AppState) -> ft.Control:
    def numero(sql: str, params: tuple = ()) -> Any:
        try:
            return app.db.scalar(sql, params) or 0
        except Exception:
            return 0

    def filas(sql: str, params: tuple = ()) -> list[dict]:
        try:
            return app.db.fetchall(sql, params)
        except Exception:
            return []

    ventas_hoy = numero(
        "SELECT ISNULL(SUM(importe),0) FROM dbo.venta "
        "WHERE fechav = CAST(GETDATE() AS date) AND estado = 'A'"
    )
    compras_hoy = numero(
        "SELECT ISNULL(SUM(importe),0) FROM dbo.compra "
        "WHERE fechac = CAST(GETDATE() AS date) AND estado = 'A'"
    )
    ventas_revision = numero("SELECT COUNT(*) FROM dbo.venta WHERE estado = 'R'")
    compras_revision = numero("SELECT COUNT(*) FROM dbo.compra WHERE estado = 'R'")
    productos = numero("SELECT COUNT(*) FROM dbo.producto")
    stock_bajo = numero(
        "SELECT COUNT(*) FROM dbo.producto WHERE stock BETWEEN 0 AND ?", (STOCK_MINIMO,)
    )
    lotes_vencer = numero(
        "SELECT COUNT(*) FROM dbo.lote WHERE stock >= 1 "
        "AND fechav BETWEEN CAST(GETDATE() AS date) AND DATEADD(day, ?, CAST(GETDATE() AS date))",
        (DIAS_VENCIMIENTO,),
    )

    tarjetas = ft.Row(
        [
            _tarjeta("Ventas aprobadas hoy", moneda(ventas_hoy), ft.Icons.POINT_OF_SALE, ft.Colors.GREEN_700),
            _tarjeta("Compras aprobadas hoy", moneda(compras_hoy), ft.Icons.LOCAL_SHIPPING, ft.Colors.BLUE_700),
            _tarjeta("Ventas en revisión", ventas_revision, ft.Icons.FACT_CHECK, ft.Colors.ORANGE_700),
            _tarjeta("Compras en revisión", compras_revision, ft.Icons.PLAYLIST_ADD_CHECK, ft.Colors.ORANGE_700),
            _tarjeta("Productos activos", productos, ft.Icons.INVENTORY_2, ft.Colors.TEAL_700),
            _tarjeta("Stock bajo", stock_bajo, ft.Icons.WARNING, ft.Colors.RED_700),
            _tarjeta(f"Lotes por vencer ({DIAS_VENCIMIENTO}d)", lotes_vencer, ft.Icons.CALENDAR_MONTH, ft.Colors.AMBER_700),
        ],
        wrap=True,
        spacing=12,
        run_spacing=12,
    )

    ventas = filas(
        "SELECT TOP 5 v.idventa, v.fechav, u.nombre AS usuario, v.importe, v.estado "
        "FROM dbo.venta v INNER JOIN dbo.usuario u ON u.idusu = v.idusu "
        "ORDER BY v.idventa DESC"
    )
    compras = filas(
        "SELECT TOP 5 c.idcompra, c.fechac, u.nombre AS usuario, c.importe, c.estado "
        "FROM dbo.compra c INNER JOIN dbo.usuario u ON u.idusu = c.idusu "
        "ORDER BY c.idcompra DESC"
    )
    tabla_ventas = tabla(
        ["N°", "Fecha", "Usuario", "Importe", "Estado"],
        [
            [f["idventa"], fecha(f["fechav"]), f["usuario"], moneda(f["importe"]), chip_estado(f["estado"])]
            for f in ventas
        ],
    )
    tabla_compras = tabla(
        ["N°", "Fecha", "Usuario", "Importe", "Estado"],
        [
            [f["idcompra"], fecha(f["fechac"]), f["usuario"], moneda(f["importe"]), chip_estado(f["estado"])]
            for f in compras
        ],
    )

    bajos = filas(
        "SELECT TOP 8 codigo, nombre, stock FROM dbo.producto "
        "WHERE stock BETWEEN 0 AND ? ORDER BY stock ASC, nombre", (STOCK_MINIMO,)
    )
    vencimientos = filas(
        "SELECT TOP 8 l.idlote, p.nombre, l.fechav, l.stock "
        "FROM dbo.lote l INNER JOIN dbo.producto p ON p.idproducto = l.idproducto "
        "WHERE l.stock >= 1 AND l.fechav BETWEEN CAST(GETDATE() AS date) "
        "AND DATEADD(day, ?, CAST(GETDATE() AS date)) ORDER BY l.fechav", (DIAS_VENCIMIENTO,)
    )
    tabla_stock = tabla(
        ["Código", "Producto", "Stock"],
        [[f["codigo"], f["nombre"], f["stock"]] for f in bajos],
        alto=260,
    )
    tabla_lotes = tabla(
        ["Lote", "Producto", "Vence", "Stock"],
        [[f["idlote"], f["nombre"], fecha(f["fechav"]), f["stock"]] for f in vencimientos],
        alto=260,
    )

    accesos = ft.Row(
        [
            boton("Ventas", ft.Icons.POINT_OF_SALE, lambda e: app.ir("ventas"), outlined=True),
            boton("Compras", ft.Icons.LOCAL_SHIPPING, lambda e: app.ir("compras"), outlined=True),
            boton("Productos", ft.Icons.INVENTORY_2, lambda e: app.ir("productos"), outlined=True),
            boton("Lotes", ft.Icons.WAREHOUSE, lambda e: app.ir("lotes"), outlined=True),
            boton("Reportes", ft.Icons.ASSESSMENT, lambda e: app.ir("reportes"), outlined=True),
            boton("Actualizar", ft.Icons.REFRESH, lambda e: _actualizar(app), outlined=True),
        ],
        wrap=True,
        spacing=8,
    )

    return ft.Column(
        [
            titulo(
                "Panel de control",
                f"Bienvenido, {app.usuario['nombre'] if app.usuario else 'usuario'} · "
                "Resumen de la operación diaria",
                ft.Icons.DASHBOARD,
            ),
            accesos,
            tarjetas,
            ft.Row([panel("Últimas ventas", tabla_ventas), panel("Últimas compras", tabla_compras)], expand=True),
            ft.Row([panel("Productos con stock bajo", tabla_stock), panel("Próximos a vencer", tabla_lotes)], expand=True),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=14,
    )


def _tarjeta(texto: str, valor: Any, icono: Any, color: Any) -> ft.Control:
    from ui import tarjeta

    return tarjeta(texto, valor, icono, color, ancho=200)


def _actualizar(app: AppState) -> None:
    try:
        app.refrescar()
        snack(app.page, "Panel actualizado")
    except Exception as exc:
        snack(app.page, f"No se pudo actualizar: {exc}", error=True)
