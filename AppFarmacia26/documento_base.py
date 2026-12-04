"""Motor genérico de formularios maestro-detalle para Ventas y Compras.

``ventas.py`` y ``compras.py`` proporcionan únicamente la configuración de su
documento y delegan aquí la lógica común. Así ambos módulos comparten las
mismas reglas de negocio:

* La cabecera se graba con ``sp_InsertarVenta`` / ``sp_InsertarCompra``.
* Cada línea se graba con ``sp_InsertarVentaDetalle`` / ``sp_InsertarCompraDetalle``.
* Aprobar y anular usan el SP de actualización de cabecera cambiando ``estado``.
* Estado ``R`` (Revisión) -> solo **Aprobar** habilitado.
* Estado ``A`` (Aprobado) -> solo **Anular** habilitado.
* Estado ``X`` (Anulado) -> ninguno de los dos habilitado.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import flet as ft

from app_state import AppState
from config import ESTADOS
from database import DatabaseError
from ui import (
    PRIMARY,
    boton,
    buscador,
    campo,
    confirmar,
    fecha,
    icono_boton,
    moneda,
    panel,
    selector,
    snack,
    tabla,
    titulo,
)

Config = dict[str, Any]


def construir_vista(app: AppState, cfg: Config) -> ft.Control:
    db = app.db
    actual: dict[str, Any] | None = None
    linea_editando: dict[str, Any] | None = None
    lineas: list[dict[str, Any]] = []

    idcol = cfg["idcol"]
    fechacol = cfg["fechacol"]
    tabla_cab = cfg["tabla"]
    detalle_tabla = cfg["detalle"]

    # ------------------------------------------------------------------
    # Controles de la cabecera
    # ------------------------------------------------------------------
    numero = campo("N° documento", ancho=140, read_only=True)
    fecha_doc = campo("Fecha", value=date.today().isoformat(), ancho=170)
    usuario = selector("Usuario", [], ancho=220)
    estado_txt = campo("Estado", value="Revisión", ancho=150, read_only=True)
    importe = campo("Importe total", value="0.00", ancho=170, read_only=True)

    buscar_doc, fila_busqueda = buscador(
        lambda e: refrescar_lista(), hint="Buscar por N° o usuario", ancho=300
    )
    filtro_estado = selector(
        "Estado", [("Todos", "Todos")] + list(ESTADOS.items()), value="Todos", ancho=150
    )
    lista_docs = ft.Container()

    btn_guardar = boton("Guardar cabecera", ft.Icons.SAVE, lambda e: guardar_cabecera(e))
    btn_nuevo = boton("Nuevo", ft.Icons.ADD_CIRCLE_OUTLINE, lambda e: nuevo(e), outlined=True)
    btn_eliminar = boton("Eliminar", ft.Icons.DELETE, lambda e: eliminar_documento(e), outlined=True)
    btn_aprobar = boton("Aprobar", ft.Icons.CHECK_CIRCLE, lambda e: cambiar_estado("A"), color=ft.Colors.GREEN_700)
    btn_anular = boton("Anular", ft.Icons.CANCEL, lambda e: cambiar_estado("X"), color=ft.Colors.RED_700, outlined=True)

    # ------------------------------------------------------------------
    # Controles del detalle
    # ------------------------------------------------------------------
    buscar_prod = campo("Buscar producto (nombre o código)", ancho=300, prefix_icon=ft.Icons.SEARCH)
    producto = selector("Producto", [], ancho=360)
    productos_disponibles: dict[str, dict[str, Any]] = {}
    cantidad = campo("Cantidad", ancho=140, keyboard_type=ft.KeyboardType.NUMBER)
    preciou = campo("Precio unitario", ancho=160, keyboard_type=ft.KeyboardType.NUMBER)
    fechav_det = campo("Fecha vencimiento", value=date.today().isoformat(), ancho=170)
    btn_agregar = boton("Agregar línea", ft.Icons.ADD, lambda e: agregar_linea(e))
    btn_actualizar_linea = boton("Actualizar línea", ft.Icons.EDIT_NOTE, lambda e: actualizar_linea(e), outlined=True)
    tabla_det = ft.Container()

    # ------------------------------------------------------------------
    # Usuarios y productos
    # ------------------------------------------------------------------
    def cargar_usuarios(
        filas: list[dict[str, Any]] | None = None,
    ) -> dict[str, str]:
        try:
            if filas is None:
                filas = db.fetchall("SELECT idusu, nombre FROM dbo.usuario ORDER BY nombre")
            return {f["idusu"]: f"{f['idusu']} · {f['nombre']}" for f in filas}
        except Exception:
            return {}

    def refrescar_usuarios(filas: list[dict[str, Any]] | None = None) -> None:
        opciones = cargar_usuarios(filas)
        usuario.options = [ft.DropdownOption(key=k, text=v) for k, v in opciones.items()]
        if app.usuario and app.usuario.get("idusu") in opciones:
            usuario.value = app.usuario["idusu"]

    def seleccionar_producto(e: Any = None) -> None:
        seleccionado = getattr(getattr(e, "control", None), "value", None)
        if seleccionado is None:
            seleccionado = producto.value
        fila = productos_disponibles.get(str(seleccionado))
        preciou.value = str(fila["preciou"]) if fila else ""
        app.page.update()

    def consulta_productos() -> tuple[str, tuple[str, str]]:
        patron = db.like(buscar_prod.value or "")
        return (
            "SELECT idproducto, codigo, nombre, precioU AS preciou FROM dbo.producto "
            "WHERE codigo LIKE ? OR nombre LIKE ? ORDER BY nombre",
            (patron, patron),
        )

    def buscar_productos(
        _: Any = None, filas: list[dict[str, Any]] | None = None
    ) -> None:
        if filas is None:
            sql, params = consulta_productos()
            try:
                filas = db.fetchall(sql, params)
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)
                return
        productos_disponibles.clear()
        productos_disponibles.update(
            {str(f["idproducto"]): f for f in filas}
        )
        opciones = {str(f["idproducto"]): f"{f['codigo']} · {f['nombre']}" for f in filas}
        producto.options = [ft.DropdownOption(key=k, text=v) for k, v in opciones.items()]
        producto.value = next(iter(opciones), None) if opciones else None
        seleccionar_producto()

    # ------------------------------------------------------------------
    # Listado de documentos
    # ------------------------------------------------------------------
    def consulta_documentos() -> tuple[str, list[Any]]:
        patron = db.like(buscar_doc.value or "")
        sql = (
            f"SELECT d.{idcol} AS id, d.{fechacol} AS fecha, d.idusu, u.nombre AS usuario, "
            f"d.importe, d.estado FROM dbo.{tabla_cab} d "
            f"INNER JOIN dbo.usuario u ON u.idusu = d.idusu "
            f"WHERE (CAST(d.{idcol} AS varchar(20)) LIKE ? OR u.idusu LIKE ? OR u.nombre LIKE ?)"
        )
        params: list[Any] = [patron, patron, patron]
        if filtro_estado.value and filtro_estado.value != "Todos":
            sql += " AND d.estado = ?"
            params.append(filtro_estado.value)
        sql += f" ORDER BY d.{idcol} DESC"
        return sql, params

    def refrescar_lista(
        _: Any = None, filas: list[dict[str, Any]] | None = None
    ) -> None:
        if filas is None:
            sql, params = consulta_documentos()
            try:
                filas = db.fetchall(sql, params)
            except Exception as exc:
                snack(app.page, f"No se pudo listar: {exc}", error=True)
                return

        datos = [
            [
                ft.TextButton(
                    str(f["id"]), on_click=lambda e, x=f: cargar_documento(x["id"])
                ),
                fecha(f["fecha"]),
                f["usuario"],
                moneda(f["importe"]),
                ft.Container(
                    content=ft.Text(ESTADOS.get(f["estado"], f["estado"] or "—"), size=11),
                    bgcolor={
                        "R": ft.Colors.ORANGE_50,
                        "A": ft.Colors.GREEN_50,
                        "X": ft.Colors.RED_50,
                    }.get(f["estado"]),
                    border_radius=10,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                ),
            ]
            for f in filas
        ]
        lista_docs.content = tabla(["N°", "Fecha", "Usuario", "Importe", "Estado"], datos, alto=300)
        app.page.update()

    # ------------------------------------------------------------------
    # Cabecera
    # ------------------------------------------------------------------
    def estado_actual() -> str:
        return (actual or {}).get("estado") or "R"

    def editable() -> bool:
        # Un documento todavía no guardado (actual is None) es editable.
        return actual is None or estado_actual() == "R"

    def actualizar_botones() -> None:
        puede_editar = editable()
        btn_guardar.disabled = not puede_editar
        btn_eliminar.disabled = not puede_editar or not lineas
        btn_aprobar.disabled = actual is None or estado_actual() != "R"
        btn_anular.disabled = actual is None or estado_actual() != "A"
        btn_agregar.disabled = actual is None or not puede_editar
        btn_actualizar_linea.disabled = actual is None or not puede_editar
        estado_txt.value = ESTADOS.get(estado_actual(), estado_actual())
        for ctrl in (fecha_doc, usuario, buscar_prod, producto, cantidad, preciou, fechav_det):
            ctrl.disabled = not puede_editar

    def nuevo(_: Any = None) -> None:
        nonlocal actual, linea_editando, lineas
        actual = None
        linea_editando = None
        lineas = []
        numero.value = ""
        fecha_doc.value = date.today().isoformat()
        estado_txt.value = ESTADOS["R"]
        importe.value = "0.00"
        if app.usuario and app.usuario.get("idusu") in [o.key for o in usuario.options]:
            usuario.value = app.usuario["idusu"]
        cantidad.value = ""
        preciou.value = ""
        refrescar_detalle()
        actualizar_botones()
        app.page.update()

    def cargar_documento(id_documento: int) -> None:
        nonlocal actual, linea_editando, lineas
        try:
            fila = db.fetchone(
                f"SELECT d.{idcol} AS id, d.{fechacol} AS fecha, d.idusu, d.importe, d.estado "
                f"FROM dbo.{tabla_cab} d WHERE d.{idcol} = ?",
                (id_documento,),
            )
            if not fila:
                return
            actual = fila
            linea_editando = None
            numero.value = str(fila["id"])
            fecha_doc.value = fecha(fila["fecha"])
            usuario.value = fila["idusu"]
            importe.value = moneda(fila["importe"])
            refrescar_detalle()
            actualizar_botones()
            app.page.update()
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)

    def guardar_cabecera(_: Any = None) -> None:
        if not editable():
            snack(app.page, "Solo se pueden modificar documentos en revisión", error=True)
            return
        if not usuario.value:
            snack(app.page, "Seleccione un usuario", error=True)
            return
        try:
            fecha_value = date.fromisoformat((fecha_doc.value or "").strip()).isoformat()
        except ValueError:
            snack(app.page, "La fecha debe tener formato AAAA-MM-DD", error=True)
            return

        try:
            if actual:
                id_doc = actual["id"]
                db.sp(
                    cfg["sp_update"],
                    fecha_value,
                    float(importe.value.replace(",", "") or 0),
                    estado_actual(),
                    usuario.value,
                    id_doc,
                )
                mensaje = "Cabecera actualizada"
            else:
                id_doc = db.sp_insert(
                    cfg["sp_insert"], fecha_value, 0, "R", usuario.value
                )
                mensaje = "Documento creado en Revisión"
            cargar_documento(int(id_doc))
            refrescar_lista()
            snack(app.page, mensaje)
        except (DatabaseError, ValueError, TypeError) as exc:
            snack(app.page, str(exc), error=True)

    def cambiar_estado(nuevo_estado: str) -> None:
        if actual is None:
            return
        if nuevo_estado == "A" and estado_actual() != "R":
            snack(app.page, "Solo se pueden aprobar documentos en revisión", error=True)
            return
        if nuevo_estado == "X" and estado_actual() != "A":
            snack(app.page, "Solo se pueden anular documentos aprobados", error=True)
            return

        if nuevo_estado == "A" and cfg["validar_stock"]:
            # Antes de aprobar se revisa que cada línea tenga lote activo y
            # stock suficiente; si no, se listan los productos problemáticos.
            try:
                pendientes = db.fetchall(
                    f"SELECT d.idproducto, d.cantidad FROM dbo.{detalle_tabla} d "
                    f"WHERE d.{idcol} = ?",
                    (actual["id"],),
                )
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)
                return
            problemas: list[tuple[int, int]] = []
            for fila in pendientes:
                idpro = int(fila["idproducto"])
                cant = int(fila["cantidad"] or 0)
                disponible = db.fetchone(
                    "SELECT ISNULL(p.stock, 0) AS stock, "
                    "(SELECT COUNT(*) FROM dbo.lote l "
                    " WHERE l.idproducto = p.idproducto "
                    "   AND ISNULL(l.stock, 0) > 0) AS lotes "
                    "FROM dbo.producto p WHERE p.idproducto = ?",
                    (idpro,),
                )
                stock = int(disponible["stock"] or 0) if disponible else 0
                lotes = int(disponible["lotes"] or 0) if disponible else 0
                if not disponible or stock <= 0 or lotes <= 0 or cant > stock:
                    problemas.append((idpro, cant))
            if problemas:
                mostrar_productos_sin_stock(
                    problemas,
                    f"No se puede aprobar el {cfg['nombre']} N° {actual['id']}: "
                    "hay líneas sin lote activo o con stock insuficiente.",
                )
                return

        texto = (
            f"¿Aprobar el {cfg['nombre']} N° {actual['id']}? "
            "El stock y los lotes se actualizarán automáticamente."
            if nuevo_estado == "A"
            else f"¿Anular el {cfg['nombre']} N° {actual['id']}?"
        )

        def hacer() -> None:
            try:
                fecha_value = date.fromisoformat((fecha_doc.value or "").strip()).isoformat()
                db.sp(
                    cfg["sp_update"],
                    fecha_value,
                    float(importe.value.replace(",", "") or 0),
                    nuevo_estado,
                    usuario.value or actual["idusu"],
                    actual["id"],
                )
                id_doc = actual["id"]
                cargar_documento(id_doc)
                refrescar_lista()
                snack(app.page, f"Documento {'aprobado' if nuevo_estado == 'A' else 'anulado'}")
            except (DatabaseError, ValueError, TypeError) as exc:
                snack(app.page, str(exc), error=True)

        confirmar(
            app.page,
            "Aprobar documento" if nuevo_estado == "A" else "Anular documento",
            texto,
            hacer,
            "Aprobar" if nuevo_estado == "A" else "Anular",
        )

    def eliminar_documento(_: Any = None) -> None:
        if not editable() or lineas:
            snack(app.page, "Retire las líneas antes de eliminar el documento", error=True)
            return

        def hacer() -> None:
            try:
                db.eliminar(
                    cfg["sp_eliminar"], tabla_cab, f"{idcol} = ?", (actual["id"],)
                )
                snack(app.page, "Documento eliminado")
                nuevo()
                refrescar_lista()
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)

        confirmar(
            app.page,
            "Eliminar documento",
            f"¿Eliminar el {cfg['nombre']} N° {actual['id']}?",
            hacer,
            "Eliminar",
        )

    # ------------------------------------------------------------------
    # Detalle
    # ------------------------------------------------------------------
    def refrescar_detalle() -> None:
        lineas.clear()
        if actual is None:
            tabla_det.content = tabla(cfg["columnas_detalle"], [], alto=280)
            app.page.update()
            return
        sql = (
            f"SELECT d.idproducto, p.codigo, p.nombre AS producto, d.cantidad, d.preciou, "
            f"d.subimporte {', d.fechav' if cfg['con_vencimiento'] else ''} "
            f"FROM dbo.{detalle_tabla} d INNER JOIN dbo.producto p ON p.idproducto = d.idproducto "
            f"WHERE d.{idcol} = ? ORDER BY d.idproducto"
        )
        try:
            filas = db.fetchall(sql, (actual["id"],))
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)
            return
        lineas.extend(filas)

        encabezados = ["ID", "Código", "Producto", "Cant.", "Precio", "Subimporte"]
        if cfg["con_vencimiento"]:
            encabezados.append("Vence")
        encabezados.append("Acciones")

        datos = []
        for f in filas:
            fila: list[Any] = [
                f["idproducto"],
                f["codigo"],
                f["producto"],
                f["cantidad"],
                moneda(f["preciou"]),
                moneda(f["subimporte"]),
            ]
            if cfg["con_vencimiento"]:
                fila.append(fecha(f.get("fechav")))
            fila.append(
                ft.Row(
                    [
                        icono_boton(ft.Icons.EDIT, "Editar línea", lambda e, x=f: editar_linea(x)),
                        icono_boton(ft.Icons.DELETE, "Quitar línea", lambda e, x=f: borrar_linea(x), ft.Colors.RED_700),
                    ],
                    spacing=0,
                )
            )
            datos.append(fila)
        tabla_det.content = tabla(encabezados, datos, alto=280)
        actualizar_botones()

    def datos_linea() -> tuple[Any, ...] | None:
        if not producto.value:
            snack(app.page, "Seleccione un producto (use el buscador)", error=True)
            return None
        try:
            cant = int(float(cantidad.value or 0))
            precio_val = float(preciou.value or 0)
        except ValueError:
            snack(app.page, "Cantidad y precio deben ser numéricos", error=True)
            return None
        if cant <= 0 or precio_val < 0:
            snack(app.page, "Cantidad debe ser > 0 y precio >= 0", error=True)
            return None
        if cfg["con_vencimiento"]:
            try:
                vence = date.fromisoformat((fechav_det.value or "").strip()).isoformat()
            except ValueError:
                snack(app.page, "Fecha de vencimiento inválida", error=True)
                return None
            return int(producto.value), cant, precio_val, vence
        return int(producto.value), cant, precio_val

    def mostrar_productos_sin_stock(
        extras: list[tuple[int, int]] | None = None,
        mensaje: str = "",
    ) -> None:
        """Muestra los productos sin lote activo o con stock insuficiente.

        ``extras`` contiene pares ``(idproducto, cantidad_solicitada)`` de la
        venta que se está intentando registrar, para incluirlos en el listado
        aunque su stock sea mayor que cero pero insuficiente para la cantidad.
        """
        extras = extras or []
        try:
            base = db.fetchall(
                "SELECT p.idproducto, p.codigo, p.nombre, "
                "ISNULL(p.stock, 0) AS stock, "
                "(SELECT COUNT(*) FROM dbo.lote l "
                " WHERE l.idproducto = p.idproducto AND ISNULL(l.stock, 0) > 0) AS lotes "
                "FROM dbo.producto p "
                "WHERE ISNULL(p.stock, 0) <= 0 "
                "   OR NOT EXISTS (SELECT 1 FROM dbo.lote l "
                "                  WHERE l.idproducto = p.idproducto "
                "                    AND ISNULL(l.stock, 0) > 0) "
                "ORDER BY p.nombre"
            )
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)
            return

        vistos: set[int] = set()
        filas: list[list[Any]] = []

        for idpro, cant in extras:
            if idpro in vistos:
                continue
            vistos.add(idpro)
            try:
                prod = db.fetchone(
                    "SELECT p.codigo, p.nombre, ISNULL(p.stock, 0) AS stock, "
                    "(SELECT COUNT(*) FROM dbo.lote l "
                    " WHERE l.idproducto = p.idproducto "
                    "   AND ISNULL(l.stock, 0) > 0) AS lotes "
                    "FROM dbo.producto p WHERE p.idproducto = ?",
                    (idpro,),
                )
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)
                return
            if not prod:
                continue
            stock = int(prod["stock"] or 0)
            lotes = int(prod["lotes"] or 0)
            if stock <= 0 or lotes <= 0:
                motivo = "Sin lote activo o sin stock"
            elif cant > stock:
                motivo = f"Stock insuficiente: pide {cant}, hay {stock}"
            else:
                motivo = "Disponible"
            filas.append(
                [prod["codigo"], prod["nombre"], stock, lotes, motivo]
            )

        for prod in base:
            idpro = int(prod["idproducto"])
            if idpro in vistos:
                continue
            vistos.add(idpro)
            filas.append(
                [
                    prod["codigo"],
                    prod["nombre"],
                    int(prod["stock"] or 0),
                    int(prod["lotes"] or 0),
                    "Sin lote activo o sin stock",
                ]
            )

        if not filas:
            snack(app.page, "No hay stock suficiente para este producto", error=True)
            return

        def cerrar(_: Any = None) -> None:
            app.page.pop_dialog()

        contenido = ft.Column(
            [
                ft.Text(mensaje, size=12, color=ft.Colors.RED_700)
                if mensaje
                else ft.Container(height=0),
                ft.Text(
                    "Productos sin lote activo o sin stock suficiente:",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                ),
                tabla(
                    ["Código", "Producto", "Stock", "Lotes activos", "Motivo"],
                    filas,
                    alto=360,
                ),
            ],
            spacing=8,
        )
        app.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Productos sin stock"),
                content=ft.Container(content=contenido, width=760),
                actions=[ft.FilledButton("Cerrar", on_click=cerrar)],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        )

    def agregar_linea(_: Any = None) -> None:
        nonlocal linea_editando
        if not editable() or actual is None:
            snack(app.page, "Debe guardar la cabecera primero", error=True)
            return
        datos = datos_linea()
        if datos is None:
            return
        try:
            if cfg["validar_stock"]:
                disponible = db.fetchone(
                    "SELECT ISNULL(p.stock, 0) AS stock, "
                    "(SELECT COUNT(*) FROM dbo.lote l "
                    " WHERE l.idproducto = p.idproducto "
                    "   AND ISNULL(l.stock, 0) > 0) AS lotes "
                    "FROM dbo.producto p WHERE p.idproducto = ?",
                    (datos[0],),
                )
                stock = int(disponible["stock"] or 0) if disponible else 0
                lotes = int(disponible["lotes"] or 0) if disponible else 0
                if not disponible or stock <= 0 or lotes <= 0 or datos[1] > stock:
                    mostrar_productos_sin_stock(
                        [(int(datos[0]), int(datos[1]))],
                        f"No se puede agregar la línea: el producto solicita {datos[1]} "
                        f"y solo hay {stock} disponible(s) en {lotes} lote(s) activo(s).",
                    )
                    return
            if cfg["con_vencimiento"]:
                db.sp(cfg["sp_det_insert"], datos[0], actual["id"], datos[1], datos[2], datos[3])
            else:
                db.sp(cfg["sp_det_insert"], datos[0], actual["id"], datos[1], datos[2])
            snack(app.page, "Línea agregada")
            linea_editando = None
            recargar_tras_detalle()
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)

    def editar_linea(fila: dict[str, Any]) -> None:
        nonlocal linea_editando
        if not editable():
            return
        # Se conserva el producto original: es la clave del registro en el
        # detalle y la que deben usar los SP de actualización en el WHERE.
        linea_editando = dict(fila)
        linea_editando["_idproducto"] = fila["idproducto"]
        producto.value = str(fila["idproducto"])
        cantidad.value = str(fila["cantidad"])
        preciou.value = str(fila["preciou"])
        if cfg["con_vencimiento"]:
            fechav_det.value = fecha(fila.get("fechav"))
        app.page.update()

    def actualizar_linea(_: Any = None) -> None:
        nonlocal linea_editando
        if not editable() or actual is None or linea_editando is None:
            snack(app.page, "Seleccione una línea para actualizar", error=True)
            return
        datos = datos_linea()
        if datos is None:
            return
        try:
            if cfg["validar_stock"]:
                disponible = db.fetchone(
                    "SELECT ISNULL(p.stock, 0) AS stock, "
                    "(SELECT COUNT(*) FROM dbo.lote l "
                    " WHERE l.idproducto = p.idproducto "
                    "   AND ISNULL(l.stock, 0) > 0) AS lotes "
                    "FROM dbo.producto p WHERE p.idproducto = ?",
                    (datos[0],),
                )
                stock = int(disponible["stock"] or 0) if disponible else 0
                lotes = int(disponible["lotes"] or 0) if disponible else 0
                if not disponible or stock <= 0 or lotes <= 0 or datos[1] > stock:
                    mostrar_productos_sin_stock(
                        [(int(datos[0]), int(datos[1]))],
                        f"No se puede actualizar la línea: el producto solicita {datos[1]} "
                        f"y solo hay {stock} disponible(s) en {lotes} lote(s) activo(s).",
                    )
                    return
            id_original = int(linea_editando.get("_idproducto", datos[0]))
            id_nuevo = datos[0]
            if cfg["con_vencimiento"]:
                db.sp(
                    cfg["sp_det_update"],
                    id_original, actual["id"], datos[1], datos[2], datos[3], id_nuevo,
                )
            else:
                db.sp(
                    cfg["sp_det_update"],
                    id_original, actual["id"], datos[1], datos[2], id_nuevo,
                )
            snack(app.page, "Línea actualizada")
            linea_editando = None
            recargar_tras_detalle()
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)

    def borrar_linea(fila: dict[str, Any]) -> None:
        if not editable() or actual is None:
            return
        if len(lineas) <= 1 and cfg["idcol"] == "idventa":
            snack(
                app.page,
                "No se puede quitar la última línea de una venta; elimine el documento o anúlelo",
                error=True,
            )
            return

        def hacer() -> None:
            try:
                where = f"idproducto = ? AND {idcol} = ?"
                db.eliminar(cfg["sp_det_eliminar"], detalle_tabla, where, (fila["idproducto"], actual["id"]))
                snack(app.page, "Línea eliminada")
                recargar_tras_detalle()
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)

        confirmar(
            app.page,
            "Quitar línea",
            f"¿Quitar {fila['producto']} del detalle?",
            hacer,
            "Quitar",
        )

    def recargar_tras_detalle() -> None:
        cab = db.fetchone(
            f"SELECT {fechacol} AS fecha, importe, estado, idusu FROM dbo.{tabla_cab} WHERE {idcol} = ?",
            (actual["id"],),
        )
        if cab:
            importe.value = moneda(cab["importe"])
        refrescar_detalle()
        refrescar_lista()
        app.page.update()

    # ------------------------------------------------------------------
    # Composición de la vista
    # ------------------------------------------------------------------
    # Usuarios, productos y listado en un único viaje a la base. Antes eran
    # tres consultas secuenciales (~140 ms cada una desde Bolivia).
    sql_productos, params_productos = consulta_productos()
    sql_docs, params_docs = consulta_documentos()
    try:
        filas_usuarios, filas_productos, filas_docs = db.fetch_many(
            [
                ("SELECT idusu, nombre FROM dbo.usuario ORDER BY nombre", ()),
                (sql_productos, params_productos),
                (sql_docs, params_docs),
            ]
        )
    except Exception as exc:  # noqa: BLE001 - la vista debe abrir igual
        snack(app.page, f"No se pudo cargar el módulo: {exc}", error=True)
        filas_usuarios, filas_productos, filas_docs = [], [], []
    refrescar_usuarios(filas_usuarios)
    # En Flet 1.x, Dropdown avisa de la selección con `on_select`.
    # `on_change` no existe en Dropdown y no dispararía el evento.
    producto.on_select = seleccionar_producto
    buscar_productos(filas=filas_productos)
    refrescar_lista(filas=filas_docs)
    refrescar_detalle()
    actualizar_botones()

    cabecera = ft.Column(
        [
            ft.Text("Cabecera", size=15, weight=ft.FontWeight.BOLD, color=PRIMARY),
            ft.Row([numero, fecha_doc, estado_txt], wrap=True),
            usuario,
            importe,
            ft.Row([btn_guardar, btn_nuevo, btn_eliminar], wrap=True, spacing=8),
            ft.Container(height=1, bgcolor=ft.Colors.BLUE_GREY_200),
            ft.Text("Aprobación", size=13, weight=ft.FontWeight.BOLD, color=PRIMARY),
            ft.Row([btn_aprobar, btn_anular], wrap=True, spacing=8),
        ],
        spacing=10,
    )

    detalle_form = ft.Column(
        [
            ft.Text("Agregar producto al detalle", size=15, weight=ft.FontWeight.BOLD, color=PRIMARY),
            ft.Row([buscar_prod, boton("Buscar", ft.Icons.SEARCH, buscar_productos, outlined=True)], wrap=True),
            producto,
            ft.Row([cantidad, preciou], wrap=True),
            fechav_det if cfg["con_vencimiento"] else ft.Container(height=0),
            ft.Row([btn_agregar, btn_actualizar_linea], wrap=True, spacing=8),
        ],
        spacing=10,
    )

    return ft.Column(
        [
            titulo(cfg["titulo"], cfg["subtitulo"], cfg["icono"]),
            ft.Row([buscar_doc, filtro_estado], wrap=True, spacing=8),
            panel(f"Listado de {cfg['nombre'].lower()}s", lista_docs),
            ft.Row(
                [
                    panel("Documento", ft.Container(content=cabecera, width=420), expand=False),
                    panel("Detalle", tabla_det),
                ],
                expand=True,
                spacing=14,
            ),
            panel("Líneas del documento", ft.Container(content=detalle_form, width=760)),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
    )
