"""Módulo: Lotes.

El script ``3-procedimientos.sql`` no incluye SPs para lotes, por lo que
las altas/cambios se hacen con SQL parametrizado. La eliminación comprueba
de todos modos si existe ``sp_EliminarLote``. Los triggers de ``4-Negocio.sql``
actualizan automáticamente el stock y el precio del producto al insertar o
modificar un lote.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import flet as ft

from app_state import AppState
from database import DatabaseError
from ui import (
    PRIMARY,
    boton,
    buscador,
    campo,
    confirmar,
    icono_boton,
    moneda,
    panel,
    selector,
    snack,
    tabla,
    titulo,
    fecha,
)


def construir_vista(app: AppState) -> ft.Control:
    db = app.db
    seleccionado: dict[str, Any] | None = None

    producto = selector("Producto", [], ancho=380)
    idcompra = campo("N° compra (opcional)", ancho=160, keyboard_type=ft.KeyboardType.NUMBER)
    fechac = campo("Fecha compra", value=date.today().isoformat(), ancho=170)
    fechav = campo("Fecha vencimiento", value=date.today().isoformat(), ancho=170)
    cantidadc = campo("Cantidad comprada", ancho=160, keyboard_type=ft.KeyboardType.NUMBER)
    stock = campo("Stock disponible", ancho=160, keyboard_type=ft.KeyboardType.NUMBER)
    costou = campo("Costo unitario", ancho=160, keyboard_type=ft.KeyboardType.NUMBER)
    tabla_lotes = ft.Container()

    def cargar_productos(filas: list[dict[str, Any]] | None = None) -> dict[str, str]:
        try:
            if filas is None:
                filas = db.fetchall(
                    "SELECT idproducto, codigo, nombre FROM dbo.producto ORDER BY nombre"
                )
            return {str(f["idproducto"]): f"{f['codigo']} · {f['nombre']}" for f in filas}
        except Exception:
            return {}

    def refrescar_productos(filas: list[dict[str, Any]] | None = None) -> None:
        opciones = cargar_productos(filas)
        producto.options = [ft.DropdownOption(key=k, text=v) for k, v in opciones.items()]

    def consulta_lotes(texto: str = "") -> tuple[str, tuple[str, str, str]]:
        patron = db.like(texto)
        return (
            "SELECT l.idlote, l.idcompra, l.idproducto, p.codigo, p.nombre AS producto, "
            "l.fechac, l.fechav, l.cantidadc, l.stock, l.costou "
            "FROM dbo.lote l INNER JOIN dbo.producto p ON p.idproducto = l.idproducto "
            "WHERE CAST(l.idlote AS varchar(20)) LIKE ? "
            "OR p.nombre LIKE ? OR p.codigo LIKE ? "
            "ORDER BY l.fechav, l.idlote",
            (patron, patron, patron),
        )

    def listar(texto: str = "") -> list[dict[str, Any]]:
        sql, params = consulta_lotes(texto)
        return db.fetchall(sql, params)

    def refrescar_tabla(
        texto: str = "", filas: list[dict[str, Any]] | None = None
    ) -> None:
        try:
            if filas is None:
                filas = listar(texto)
        except Exception as exc:
            snack(app.page, f"No se pudo listar lotes: {exc}", error=True)
            return
        datos = []
        for f in filas:
            vence_pronto = False
            try:
                vence_pronto = f["fechav"] and f["fechav"] <= date.today()
            except (TypeError, AttributeError):
                pass
            datos.append(
                [
                    f["idlote"],
                    f["codigo"],
                    f["producto"],
                    f["idcompra"] or "—",
                    ft.Text(fecha(f["fechav"]), color=ft.Colors.RED_700 if vence_pronto else None, size=12),
                    f["cantidadc"],
                    f["stock"],
                    moneda(f["costou"]),
                    ft.Row(
                        [
                            icono_boton(ft.Icons.EDIT, "Editar", lambda e, x=f: editar(x)),
                            icono_boton(ft.Icons.DELETE, "Eliminar", lambda e, x=f: borrar(x), ft.Colors.RED_700),
                        ],
                        spacing=0,
                    ),
                ]
            )
        tabla_lotes.content = tabla(
            ["Lote", "Código", "Producto", "Compra", "Vence", "Cant.", "Stock", "Costo", "Acciones"],
            datos,
            alto=520,
        )
        app.page.update()

    def nuevo(_: Any = None) -> None:
        nonlocal seleccionado
        seleccionado = None
        producto.value = None
        idcompra.value = ""
        fechac.value = date.today().isoformat()
        fechav.value = date.today().isoformat()
        cantidadc.value = ""
        stock.value = ""
        costou.value = ""
        app.page.update()

    def editar(fila: dict[str, Any]) -> None:
        nonlocal seleccionado
        seleccionado = fila
        producto.value = str(fila["idproducto"])
        idcompra.value = str(fila["idcompra"] or "")
        fechac.value = fecha(fila["fechac"])
        fechav.value = fecha(fila["fechav"])
        cantidadc.value = str(fila["cantidadc"])
        stock.value = str(fila["stock"])
        costou.value = str(fila["costou"])
        app.page.update()

    def validar() -> tuple[int | None, int, int, float, str, str] | None:
        if not producto.value:
            snack(app.page, "Seleccione un producto", error=True)
            return None
        try:
            fecha_compra = date.fromisoformat((fechac.value or "").strip()).isoformat()
            fecha_vence = date.fromisoformat((fechav.value or "").strip()).isoformat()
            cant = int(float(cantidadc.value or 0))
            st = int(float(stock.value or cant))
            costo = float(costou.value or 0)
        except ValueError:
            snack(app.page, "Revise fechas (AAAA-MM-DD) y valores numéricos", error=True)
            return None
        if cant <= 0 or st < 0 or costo < 0:
            snack(
                app.page,
                "Cantidad debe ser mayor que 0; el stock y el costo no pueden ser negativos",
                error=True,
            )
            return None
        compra_id = None
        if (idcompra.value or "").strip():
            try:
                compra_id = int(idcompra.value)
            except ValueError:
                snack(app.page, "El N° de compra debe ser numérico", error=True)
                return None
        return compra_id, cant, st, costo, fecha_compra, fecha_vence

    def guardar(_: Any = None) -> None:
        datos = validar()
        if datos is None:
            return
        compra_id, cant, st, costo, fecha_compra, fecha_vence = datos
        try:
            if seleccionado:
                producto_anterior = seleccionado["idproducto"]
                producto_nuevo = int(producto.value)
                db.execute(
                    "UPDATE dbo.lote SET idproducto = ?, idcompra = ?, fechac = ?, fechav = ?, "
                    "cantidadc = ?, stock = ?, costou = ? WHERE idlote = ?",
                    (
                        producto_nuevo, compra_id, fecha_compra, fecha_vence,
                        cant, st, costo, seleccionado["idlote"],
                    ),
                )
                # Los triggers corregidos ya recalculan ambos productos; se
                # mantiene esta sincronización como red de seguridad para
                # bases de datos que aún no tengan los triggers actualizados.
                if producto_anterior != producto_nuevo:
                    db.sp("sp_ActualizarStockProducto", producto_anterior)
                    db.sp("sp_PrecioUnitario", producto_anterior)
                    db.sp("sp_ActualizarStockProducto", producto_nuevo)
                    db.sp("sp_PrecioUnitario", producto_nuevo)
                mensaje = "Lote actualizado"
            else:
                db.execute(
                    "INSERT INTO dbo.lote (idcompra, idproducto, fechac, fechav, cantidadc, stock, costou) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (compra_id, int(producto.value), fecha_compra, fecha_vence, cant, st, costo),
                )
                mensaje = "Lote registrado"
            snack(app.page, mensaje)
            nuevo()
            refrescar_tabla(campo_busqueda.value or "")
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)

    def borrar(fila: dict[str, Any]) -> None:
        def hacer() -> None:
            try:
                db.eliminar("sp_EliminarLote", "lote", "idlote = ?", (fila["idlote"],))
                # Los triggers no recalculan stock al borrar: se fuerza aquí.
                db.sp("sp_ActualizarStockProducto", fila["idproducto"])
                snack(app.page, "Lote eliminado y stock sincronizado")
                nuevo()
                refrescar_tabla(campo_busqueda.value or "")
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)

        confirmar(
            app.page,
            "Eliminar lote",
            f"¿Eliminar el lote N° {fila['idlote']} de {fila['producto']}?",
            hacer,
            "Eliminar",
        )

    def sincronizar(_: Any = None) -> None:
        try:
            ids = db.fetchall("SELECT DISTINCT idproducto FROM dbo.lote")
            for fila in ids:
                db.sp("sp_ActualizarStockProducto", fila["idproducto"])
            snack(app.page, "Stock de productos sincronizado con los lotes")
            refrescar_tabla(campo_busqueda.value or "")
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)

    campo_busqueda, fila_busqueda = buscador(lambda e: refrescar_tabla(campo_busqueda.value or ""))

    formulario = ft.Column(
        [
            ft.Text("Datos del lote", size=15, weight=ft.FontWeight.BOLD, color=PRIMARY),
            producto,
            idcompra,
            ft.Row([fechac, fechav], wrap=True),
            ft.Row([cantidadc, stock], wrap=True),
            costou,
            ft.Row(
                [
                    boton("Guardar", ft.Icons.SAVE, guardar),
                    boton("Nuevo", ft.Icons.ADD_CIRCLE_OUTLINE, nuevo, outlined=True),
                    boton("Sincronizar stock", ft.Icons.SYNC, sincronizar, outlined=True),
                ],
                wrap=True,
            ),
        ],
        spacing=10,
    )

    # Productos y lotes en un único viaje a la base.
    sql_lotes, params_lotes = consulta_lotes()
    try:
        filas_productos, filas_lotes = db.fetch_many(
            [
                ("SELECT idproducto, codigo, nombre FROM dbo.producto ORDER BY nombre", ()),
                (sql_lotes, params_lotes),
            ]
        )
    except Exception as exc:  # noqa: BLE001 - la vista debe abrir igual
        snack(app.page, f"No se pudo cargar lotes: {exc}", error=True)
        filas_productos, filas_lotes = [], []
    refrescar_productos(filas_productos)
    refrescar_tabla(filas=filas_lotes)

    return ft.Column(
        [
            titulo("Lotes", "Control de lotes, vencimientos y stock disponible", ft.Icons.WAREHOUSE),
            fila_busqueda,
            ft.Row(
                [
                    panel("Formulario", ft.Container(content=formulario, width=460), expand=False),
                    panel("Listado de lotes", tabla_lotes),
                ],
                expand=True,
                spacing=14,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
    )
