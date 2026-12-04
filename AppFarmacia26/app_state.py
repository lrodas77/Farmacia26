"""Estado global de la aplicación y navegación entre módulos."""

from __future__ import annotations

from typing import Any, Callable

import flet as ft

from database import Database


class AppState:
    """Comparte página, conexión, usuario y navegación con todos los módulos."""

    def __init__(self, page: ft.Page, db: Database) -> None:
        self.page = page
        self.db = db
        self.usuario: dict[str, Any] | None = None
        self.modulo_actual: str = "dashboard"
        self.builders: dict[str, Callable[["AppState"], ft.Control]] = {}
        self.contenido = ft.Container(expand=True, padding=20)
        self.nav_botones: dict[str, ft.Control] = {}
        self.shell_builder: Callable[["AppState"], ft.Control] | None = None

    # ------------------------------------------------------------------
    # Sesión
    # ------------------------------------------------------------------
    def iniciar_sesion(self, usuario: dict[str, Any]) -> None:
        self.usuario = usuario
        self.page.session.store.set("farmacia_usuario", usuario)
        self.mostrar_shell()
        self.ir("dashboard")

    def cerrar_sesion(self) -> None:
        self.page.session.store.remove("farmacia_usuario")
        self.usuario = None
        self.mostrar_login()

    def restaurar_sesion(self) -> bool:
        guardado = self.page.session.store.get("farmacia_usuario")
        if not guardado:
            return False
        self.usuario = guardado
        self.mostrar_shell()
        self.ir("dashboard")
        return True

    # ------------------------------------------------------------------
    # Navegación
    # ------------------------------------------------------------------
    def mostrar_login(self) -> None:
        from login import construir_vista

        self.page.controls.clear()
        self.page.controls.append(construir_vista(self))
        self.page.update()

    def mostrar_shell(self) -> None:
        if self.shell_builder is None:
            raise RuntimeError("El constructor del shell no fue registrado")
        self.page.controls.clear()
        self.page.controls.append(self.shell_builder(self))
        self.page.update()

    def ir(self, modulo: str) -> None:
        if modulo not in self.builders:
            modulo = "dashboard"
        self.modulo_actual = modulo
        self.refrescar()

    def _vista_cargando(self, modulo: str) -> ft.Control:
        """Placeholder inmediato mientras se consultan los datos del módulo."""
        return ft.Container(
            content=ft.Column(
                [
                    ft.ProgressRing(width=34, height=34, stroke_width=3),
                    ft.Text(
                        f"Cargando {modulo}…",
                        size=13,
                        color=ft.Colors.BLUE_GREY_600,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=14,
            ),
            alignment=ft.Alignment.CENTER,
            expand=True,
        )

    def refrescar(self) -> None:
        builder = self.builders.get(self.modulo_actual)
        if builder is None:
            return
        # Se pinta primero un indicador y se envía al navegador; las consultas
        # a somee y el armado de la vista ocurren después. El usuario ve la
        # pantalla de carga de inmediato en lugar de una interfaz congelada.
        self.contenido.content = self._vista_cargando(self.modulo_actual)
        try:
            self.page.update()
        except Exception:
            pass
        try:
            self.contenido.content = builder(self)
        except Exception as exc:
            import traceback

            traceback.print_exc()
            self.contenido.content = ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.RED_700, size=48),
                        ft.Text(
                            f"Error al abrir el módulo: {exc}",
                            color=ft.Colors.RED_700,
                            size=14,
                            selectable=True,
                        ),
                    ],
                    spacing=12,
                ),
                padding=24,
            )
        self._resaltar_navegacion()
        self.page.update()

    def _resaltar_navegacion(self) -> None:
        for clave, boton in self.nav_botones.items():
            activo = clave == self.modulo_actual
            boton.bgcolor = ft.Colors.BLUE_50 if activo else ft.Colors.BLUE_700
            boton.color = ft.Colors.BLUE_700 if activo else ft.Colors.WHITE
