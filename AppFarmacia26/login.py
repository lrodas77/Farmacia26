"""Pantalla de inicio de sesión de Farmacia26."""

from __future__ import annotations

from typing import Any

import flet as ft

from app_state import AppState
from ui import PRIMARY, BACKGROUND, boton, campo, snack


def construir_vista(app: AppState) -> ft.Control:
    usuario = campo("Usuario", ancho=320, prefix_icon=ft.Icons.PERSON, autofocus=True)
    clave = campo(
        "Clave",
        ancho=320,
        password=True,
        can_reveal_password=True,
        prefix_icon=ft.Icons.LOCK,
    )
    mensaje = ft.Text("", color=ft.Colors.RED_700, size=12, visible=False)
    cargando = ft.ProgressRing(visible=False, width=20, height=20)

    def ingresar(_: Any = None) -> None:
        mensaje.visible = False
        if not usuario.value or not clave.value:
            mensaje.value = "Ingrese usuario y clave."
            mensaje.visible = True
            app.page.update()
            return

        cargando.visible = True
        app.page.update()
        try:
            fila = app.db.fetchone(
                "SELECT idusu, nombre, estado FROM dbo.usuario WHERE idusu = ? AND clave = ?",
                (usuario.value.strip(), clave.value),
            )
            if fila is None:
                mensaje.value = "Usuario o clave incorrectos."
                mensaje.visible = True
                snack(app.page, "Credenciales inválidas", error=True)
                return

            if (fila.get("estado") or "").strip().upper() != "A":
                mensaje.value = "El usuario está inactivo."
                mensaje.visible = True
                snack(app.page, "El usuario está inactivo", error=True)
                return

            app.iniciar_sesion(
                {
                    "idusu": fila["idusu"],
                    "nombre": fila["nombre"],
                    "estado": fila["estado"],
                }
            )
        except Exception as exc:  # DatabaseError u otros
            mensaje.value = f"No se pudo validar el acceso: {exc}"
            mensaje.visible = True
            snack(app.page, f"Error de conexión: {exc}", error=True)
        finally:
            cargando.visible = False
            app.page.update()

    formulario = ft.Column(
        [
            ft.Icon(ft.Icons.MEDICAL_SERVICES, color=PRIMARY, size=54),
            ft.Text("Farmacia26", size=30, weight=ft.FontWeight.BOLD, color=PRIMARY),
            ft.Text("Gestión integral de farmacia", size=14, color=ft.Colors.BLUE_GREY_700),
            ft.Container(height=20),
            usuario,
            clave,
            ft.Row([cargando, boton("Ingresar", ft.Icons.LOGIN, ingresar, ancho=320)]),
            mensaje,
            ft.Container(height=8),
            ft.Text("Acceso por defecto: admin / admin", size=11, color=ft.Colors.BLUE_GREY_500),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=12,
        width=380,
    )

    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Card(
                        content=ft.Container(content=formulario, padding=34),
                        elevation=8,
                    ),
                    padding=20,
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        ),
        bgcolor=BACKGROUND,
        expand=True,
    )
