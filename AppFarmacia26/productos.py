"""Módulo: Gestión de Productos.

Altas y modificaciones mediante ``sp_InsertarProducto`` / ``sp_ActualizarProducto``.
La baja usa ``eliminar()`` (SP de baja si existe, DELETE parametrizado si no).
"""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from carga_masiva import cargar_desde_archivo
from database import DatabaseError
from ui import (
    MUTED,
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
)


def construir_vista(app: AppState) -> ft.Control:
    db = app.db
    seleccionado: dict[str, Any] | None = None

    codigo = campo("Código", max_length=10, ancho=200)
    nombre = campo("Nombre", max_length=50, ancho=380)
    stock = campo("Stock", ancho=140, keyboard_type=ft.KeyboardType.NUMBER)
    precio = campo("Precio unitario", ancho=160, keyboard_type=ft.KeyboardType.NUMBER)
    composicion = campo("Composición", max_length=100, ancho=380)
    linea = selector("Línea", [], ancho=200)

    tabla_productos = ft.Container()

    def cargar_lineas(
        filas: list[dict[str, Any]] | None = None,
    ) -> dict[str, str]:
        try:
            if filas is None:
                filas = db.fetchall("SELECT idlinea, nombre FROM dbo.linea ORDER BY nombre")
            return {str(f["idlinea"]): f["nombre"] for f in filas}
        except Exception:
            return {}

    def refrescar_lineas(filas: list[dict[str, Any]] | None = None) -> None:
        opciones = cargar_lineas(filas)
        linea.options = [ft.DropdownOption(key=k, text=v) for k, v in opciones.items()]

    def consulta_productos(texto: str = "") -> tuple[str, tuple[str, str]]:
        patron = db.like(texto)
        return (
            "SELECT p.idproducto, p.codigo, p.nombre, p.stock, p.precioU, "
            "p.composicion, ISNULL(l.nombre, '') AS linea, p.idlinea "
            "FROM dbo.producto p LEFT JOIN dbo.linea l ON l.idlinea = p.idlinea "
            "WHERE p.codigo LIKE ? OR p.nombre LIKE ? "
            "ORDER BY p.nombre",
            (patron, patron),
        )

    def listar(texto: str = "") -> list[dict[str, Any]]:
        sql, params = consulta_productos(texto)
        return db.fetchall(sql, params)

    def refrescar_tabla(
        texto: str = "", filas: list[dict[str, Any]] | None = None
    ) -> None:
        try:
            if filas is None:
                filas = listar(texto)
        except Exception as exc:
            snack(app.page, f"No se pudo listar productos: {exc}", error=True)
            return
        datos = []
        for f in filas:
            datos.append(
                [
                    f["idproducto"],
                    f["codigo"],
                    f["nombre"],
                    f["stock"],
                    moneda(f["precioU"]),
                    f["composicion"] or "",
                    f["linea"],
                    ft.Row(
                        [
                            icono_boton(ft.Icons.EDIT, "Editar", lambda e, x=f: editar(x)),
                            icono_boton(ft.Icons.DELETE, "Eliminar", lambda e, x=f: borrar(x), ft.Colors.RED_700),
                        ],
                        spacing=0,
                    ),
                ]
            )
        tabla_productos.content = tabla(
            ["ID", "Código", "Nombre", "Stock", "Precio", "Composición", "Línea", "Acciones"],
            datos,
            alto=520,
        )
        app.page.update()

    def nuevo(_: Any = None) -> None:
        nonlocal seleccionado
        seleccionado = None
        for ctrl in (codigo, nombre, stock, precio, composicion):
            ctrl.value = ""
        linea.value = None
        app.page.update()

    def editar(fila: dict[str, Any]) -> None:
        nonlocal seleccionado
        seleccionado = fila
        codigo.value = fila["codigo"]
        nombre.value = fila["nombre"]
        stock.value = str(fila["stock"])
        precio.value = str(fila["precioU"])
        composicion.value = fila["composicion"] or ""
        linea.value = str(fila["idlinea"]) if fila["idlinea"] is not None else None
        app.page.update()

    def guardar(_: Any = None) -> None:
        nonlocal seleccionado
        try:
            if not (codigo.value or "").strip() or not (nombre.value or "").strip():
                snack(app.page, "Código y nombre son obligatorios", error=True)
                return
            if not linea.value:
                snack(app.page, "Seleccione una línea", error=True)
                return
            try:
                stock_val = int(float(stock.value or 0))
                precio_val = float(precio.value or 0)
            except ValueError:
                snack(app.page, "Stock y precio deben ser numéricos", error=True)
                return
            if stock_val < 0 or precio_val < 0:
                snack(app.page, "Stock y precio no pueden ser negativos", error=True)
                return

            if seleccionado:
                db.sp(
                    "sp_ActualizarProducto",
                    codigo.value.strip(),
                    nombre.value.strip(),
                    stock_val,
                    precio_val,
                    (composicion.value or "").strip() or None,
                    int(linea.value),
                    seleccionado["idproducto"],
                )
                mensaje = "Producto actualizado"
            else:
                db.sp_insert(
                    "sp_InsertarProducto",
                    codigo.value.strip(),
                    nombre.value.strip(),
                    stock_val,
                    precio_val,
                    (composicion.value or "").strip() or None,
                    int(linea.value),
                )
                mensaje = "Producto registrado"

            snack(app.page, mensaje)
            nuevo()
            refrescar_tabla(campo_busqueda.value or "")
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)

    def borrar(fila: dict[str, Any]) -> None:
        def hacer() -> None:
            try:
                db.eliminar(
                    "sp_EliminarProducto",
                    "producto",
                    "idproducto = ?",
                    (fila["idproducto"],),
                )
                snack(app.page, "Producto eliminado")
                nuevo()
                refrescar_tabla(campo_busqueda.value or "")
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)

        confirmar(
            app.page,
            "Eliminar producto",
            f"¿Eliminar '{fila['nombre']}'? Esta acción no se puede deshacer.",
            hacer,
            "Eliminar",
        )

    def nueva_linea(_: Any = None) -> None:
        nombre_linea = ft.TextField(label="Nombre de la línea", max_length=20, autofocus=True)

        def aceptar(_: Any = None) -> None:
            if not (nombre_linea.value or "").strip():
                snack(app.page, "Ingrese el nombre de la línea", error=True)
                return
            try:
                db.sp("sp_InsertarLinea", nombre_linea.value.strip())
                app.page.pop_dialog()
                refrescar_lineas()
                app.page.update()
                snack(app.page, "Línea agregada")
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)

        app.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Nueva línea"),
                content=ft.Container(content=nombre_linea, width=300),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: app.page.pop_dialog()),
                    ft.FilledButton("Guardar", on_click=aceptar),
                ],
            )
        )

    campo_busqueda, fila_busqueda = buscador(lambda e: refrescar_tabla(campo_busqueda.value or ""))

    # ------------------------------------------------------------------
    # Carga masiva desde archivo (Excel, CSV o TXT)
    # ------------------------------------------------------------------
    selector_archivos = getattr(app, "_selector_productos", None)
    if selector_archivos is None:
        # FilePicker es un Service en Flet 1.x: se auto-registra en la página
        # al crearse (no debe ir en page.overlay ni en page.services).
        selector_archivos = ft.FilePicker()
        app._selector_productos = selector_archivos

    ruta_archivo = campo("Archivo seleccionado", ancho=520, read_only=True)
    hoja_excel = campo("Hoja (Excel)", value="Productos", ancho=150)
    estado_archivo = ft.Text(
        "Formatos admitidos: Excel, CSV y TXT. Columnas: CODIGO, NOMBRE, STOCK, "
        "PRECIOU, COMPOSICION, IDLINEA.",
        size=11,
        color=MUTED,
    )

    async def seleccionar_archivo(_: Any = None) -> None:
        archivos = await selector_archivos.pick_files(
            dialog_title="Seleccionar archivo de productos",
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["xlsx", "xls", "xlsm", "xlsb", "csv", "txt"],
            allow_multiple=False,
            with_data=True,
        )
        if not archivos:
            return
        archivo = archivos[0]
        ruta = getattr(archivo, "path", None)
        nombre = getattr(archivo, "name", "archivo")
        contenido = getattr(archivo, "bytes", None)

        if not ruta and contenido:
            # En Flet web el navegador no expone la ruta del sistema; el archivo
            # llega como bytes y se guarda temporalmente para cargarlo.
            from pathlib import Path
            import tempfile

            temporal = Path(tempfile.gettempdir()) / f"farmacia_carga_{nombre}"
            temporal.write_bytes(contenido)
            ruta = str(temporal)

        if not ruta:
            snack(
                app.page,
                "No se pudo obtener la ruta del archivo. "
                "Si usas la app en web, vuelve a intentarlo; el archivo se procesará desde su contenido.",
                error=True,
            )
            return
        ruta_archivo.value = ruta
        estado_archivo.value = f"Archivo listo: {nombre}"
        app.page.update()

    def cargar_archivo(_: Any = None) -> None:
        ruta = (ruta_archivo.value or "").strip()
        if not ruta:
            snack(app.page, "Seleccione primero un archivo", error=True)
            return
        try:
            cantidad = cargar_desde_archivo(
                app.db, ruta, hoja_excel.value or "Productos"
            )
        except Exception as exc:
            snack(app.page, f"No se pudo cargar el archivo: {exc}", error=True)
            return
        snack(app.page, f"{cantidad} productos cargados desde el archivo")
        refrescar_tabla(campo_busqueda.value or "")

    carga_masiva = ft.Column(
        [
            ft.Text("Seleccione un archivo para cargar productos", size=13, color=MUTED),
            estado_archivo,
            ft.Row(
                [
                    ruta_archivo,
                    boton("Seleccionar archivo", ft.Icons.ATTACH_FILE, seleccionar_archivo, outlined=True),
                ],
                wrap=True,
                spacing=8,
            ),
            ft.Row(
                [
                    hoja_excel,
                    boton("Cargar desde Archivo", ft.Icons.UPLOAD_FILE, cargar_archivo),
                ],
                wrap=True,
                spacing=8,
            ),
        ],
        spacing=8,
    )

    formulario = ft.Column(
        [
            ft.Text("Datos del producto", size=15, weight=ft.FontWeight.BOLD, color=PRIMARY),
            codigo,
            nombre,
            ft.Row([stock, precio], wrap=True),
            composicion,
            ft.Row([linea, boton("Nueva línea", ft.Icons.ADD, nueva_linea, outlined=True)], wrap=True),
            ft.Row(
                [
                    boton("Guardar", ft.Icons.SAVE, guardar),
                    boton("Nuevo", ft.Icons.ADD_CIRCLE_OUTLINE, nuevo, outlined=True),
                ],
                wrap=True,
            ),
        ],
        spacing=10,
    )

    # Líneas y listado se piden en un solo viaje a la base.
    sql_productos, params_productos = consulta_productos()
    try:
        filas_lineas, filas_productos = db.fetch_many(
            [
                ("SELECT idlinea, nombre FROM dbo.linea ORDER BY nombre", ()),
                (sql_productos, params_productos),
            ]
        )
    except Exception as exc:  # noqa: BLE001 - la vista debe abrir igual
        snack(app.page, f"No se pudo cargar productos: {exc}", error=True)
        filas_lineas, filas_productos = [], []
    refrescar_lineas(filas_lineas)
    refrescar_tabla(filas=filas_productos)

    return ft.Column(
        [
            titulo("Gestión de productos", "Altas, cambios, búsqueda y control de stock", ft.Icons.INVENTORY_2),
            fila_busqueda,
            panel("Carga masiva de productos", carga_masiva, expand=False),
            ft.Row(
                [
                    panel("Formulario", ft.Container(content=formulario, width=440), expand=False),
                    panel("Listado de productos", tabla_productos),
                ],
                expand=True,
                spacing=14,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
    )
