"""Módulo: Usuarios.

Altas y modificaciones con ``sp_InsertarUsuario`` / ``sp_ActualizarUsuario``.
"""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from config import ESTADO_USUARIO
from database import DatabaseError
from ui import (
    PRIMARY,
    boton,
    buscador,
    campo,
    confirmar,
    icono_boton,
    panel,
    selector,
    snack,
    tabla,
    titulo,
)


def construir_vista(app: AppState) -> ft.Control:
    db = app.db
    seleccionado: dict[str, Any] | None = None

    idusu = campo("ID usuario", max_length=10, ancho=200)
    nombre = campo("Nombre", max_length=50, ancho=340)
    clave = campo("Clave", max_length=10, password=True, can_reveal_password=True, ancho=200)
    estado = selector("Estado", ESTADO_USUARIO, value="A", ancho=180)
    tabla_usuarios = ft.Container()

    def listar(texto: str = "") -> list[dict[str, Any]]:
        patron = db.like(texto)
        return db.fetchall(
            "SELECT idusu, nombre, clave, estado FROM dbo.usuario "
            "WHERE idusu LIKE ? OR nombre LIKE ? ORDER BY nombre",
            (patron, patron),
        )

    def refrescar_tabla(texto: str = "") -> None:
        try:
            filas = listar(texto)
        except Exception as exc:
            snack(app.page, f"No se pudo listar usuarios: {exc}", error=True)
            return
        datos = [
            [
                f["idusu"],
                f["nombre"],
                "••••••",
                ft.Container(
                    content=ft.Text(ESTADO_USUARIO.get(f["estado"], f["estado"] or "—"), size=11),
                    bgcolor=ft.Colors.GREEN_50 if f["estado"] == "A" else ft.Colors.RED_50,
                    border_radius=10,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                ),
                ft.Row(
                    [
                        icono_boton(ft.Icons.EDIT, "Editar", lambda e, x=f: editar(x)),
                        icono_boton(ft.Icons.DELETE, "Eliminar", lambda e, x=f: borrar(x), ft.Colors.RED_700),
                    ],
                    spacing=0,
                ),
            ]
            for f in filas
        ]
        tabla_usuarios.content = tabla(
            ["ID", "Nombre", "Clave", "Estado", "Acciones"], datos, alto=520
        )
        app.page.update()

    def nuevo(_: Any = None) -> None:
        nonlocal seleccionado
        seleccionado = None
        idusu.value = ""
        idusu.read_only = False
        nombre.value = ""
        clave.value = ""
        estado.value = "A"
        app.page.update()

    def editar(fila: dict[str, Any]) -> None:
        nonlocal seleccionado
        seleccionado = fila
        idusu.value = fila["idusu"]
        idusu.read_only = True
        nombre.value = fila["nombre"]
        clave.value = fila["clave"] or ""
        estado.value = fila["estado"]
        app.page.update()

    def guardar(_: Any = None) -> None:
        nonlocal seleccionado
        if not (idusu.value or "").strip() or not (nombre.value or "").strip():
            snack(app.page, "ID y nombre son obligatorios", error=True)
            return
        if not estado.value:
            snack(app.page, "Seleccione el estado", error=True)
            return
        try:
            if seleccionado:
                db.sp(
                    "sp_ActualizarUsuario",
                    seleccionado["idusu"],
                    nombre.value.strip(),
                    clave.value or "",
                    estado.value,
                )
                mensaje = "Usuario actualizado"
            else:
                db.sp_insert(
                    "sp_InsertarUsuario",
                    idusu.value.strip(),
                    nombre.value.strip(),
                    clave.value or "",
                    estado.value,
                )
                mensaje = "Usuario registrado"
            snack(app.page, mensaje)
            nuevo()
            refrescar_tabla(campo_busqueda.value or "")
        except DatabaseError as exc:
            snack(app.page, str(exc), error=True)

    def borrar(fila: dict[str, Any]) -> None:
        if app.usuario and app.usuario.get("idusu") == fila["idusu"]:
            snack(app.page, "No puede eliminar el usuario con el que está sesionado", error=True)
            return

        def hacer() -> None:
            try:
                db.eliminar(
                    "sp_EliminarUsuario", "usuario", "idusu = ?", (fila["idusu"],)
                )
                snack(app.page, "Usuario eliminado")
                refrescar_tabla(campo_busqueda.value or "")
            except DatabaseError as exc:
                snack(app.page, str(exc), error=True)

        confirmar(
            app.page,
            "Eliminar usuario",
            f"¿Eliminar al usuario '{fila['nombre']}'?",
            hacer,
            "Eliminar",
        )

    campo_busqueda, fila_busqueda = buscador(lambda e: refrescar_tabla(campo_busqueda.value or ""))

    formulario = ft.Column(
        [
            ft.Text("Datos del usuario", size=15, weight=ft.FontWeight.BOLD, color=PRIMARY),
            idusu,
            nombre,
            clave,
            estado,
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

    refrescar_tabla()

    return ft.Column(
        [
            titulo("Usuarios", "Gestión de accesos al sistema", ft.Icons.PEOPLE),
            fila_busqueda,
            ft.Row(
                [
                    panel("Formulario", ft.Container(content=formulario, width=400), expand=False),
                    panel("Listado de usuarios", tabla_usuarios),
                ],
                expand=True,
                spacing=14,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=12,
    )
