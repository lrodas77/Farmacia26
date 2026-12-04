"""Punto de entrada de la aplicación Farmacia26 (Flet 1.x).

Ejecutar desde esta carpeta con:

    python main.py

Para abrirla en el navegador:

    python main.py --web
"""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

import flet as ft

from app_state import AppState
from config import DB_NAME, DB_SERVER
from database import Database
from ui import BACKGROUND, PRIMARY
import compras
import dashboard
import lotes
import productos
import reportes
import usuarios
import ventas

MODULOS = [
    ("dashboard", "Panel de control", ft.Icons.DASHBOARD),
    ("productos", "Productos", ft.Icons.INVENTORY_2),
    ("compras", "Compras", ft.Icons.LOCAL_SHIPPING),
    ("ventas", "Ventas", ft.Icons.POINT_OF_SALE),
    ("lotes", "Lotes", ft.Icons.WAREHOUSE),
    ("reportes", "Reportes", ft.Icons.ASSESSMENT),
    ("usuarios", "Usuarios", ft.Icons.PEOPLE),
]


_BD_CALIENTE = threading.Event()
_BD_LOCK = threading.Lock()


def _calentar_base(db: Database) -> None:
    """Abre una conexión en segundo plano para dejar listo el pool de pyodbc.

    La primera conexión a somee tarda ~2 s (TLS + autenticación). Antes se
    hacía de forma síncrona al crear cada sesión, retrasando el login. Ahora
    ocurre en un hilo aparte y el formulario aparece de inmediato.
    """
    if _BD_CALIENTE.is_set():
        return
    with _BD_LOCK:
        if _BD_CALIENTE.is_set():
            return
        try:
            db.probe()
            _BD_CALIENTE.set()
            print(
                f"[farmacia26] Conexión a SQL Server OK: {DB_SERVER}/{DB_NAME}",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001 - solo se registra
            print(f"[farmacia26] ERROR de conexión a SQL Server: {exc}", flush=True)


def main(page: ft.Page) -> None:
    # ------------------------------------------------------------------
    # Configuración de la ventana / tema
    # ------------------------------------------------------------------
    page.title = "Farmacia26"
    page.bgcolor = BACKGROUND
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window.width = 1360
    page.window.height = 820
    page.window.min_width = 1080
    page.window.min_height = 680

    # ------------------------------------------------------------------
    # Estado y módulos
    # ------------------------------------------------------------------
    app = AppState(page, Database())

    # Diagnóstico de despliegue sin bloquear el login (nunca imprime la clave).
    threading.Thread(target=_calentar_base, args=(app.db,), daemon=True).start()

    app.shell_builder = construir_shell
    app.builders = {
        "dashboard": dashboard.construir_vista,
        "productos": productos.construir_vista,
        "compras": compras.construir_vista,
        "ventas": ventas.construir_vista,
        "lotes": lotes.construir_vista,
        "reportes": reportes.construir_vista,
        "usuarios": usuarios.construir_vista,
    }

    if not app.restaurar_sesion():
        app.mostrar_login()


# ---------------------------------------------------------------------------
# Servidor web
# ---------------------------------------------------------------------------
# Extensiones y carpetas de los recursos estáticos de Flet/Flutter. Se cachean
# en el navegador y en el CDN de Render para que las visitas siguientes no
# vuelvan a descargar ~6 MB de motor Flutter.
_ESTATICOS_EXT = (
    ".js", ".wasm", ".css", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
    ".json", ".ttf", ".otf", ".woff", ".woff2",
)
_ESTATICOS_DIR = ("/canvaskit/", "/assets/", "/icons/")

_TIPO_ESTATICO = {
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".wasm": "application/wasm",
    ".json": "application/json",
    ".css": "text/css; charset=utf-8",
    ".otf": "font/otf",
    ".ttf": "font/ttf",
}


def _es_estatico(ruta: str) -> bool:
    return ruta.startswith(_ESTATICOS_DIR) or ruta.endswith(_ESTATICOS_EXT)


def _servir_web(puerto: int) -> None:
    """Sirve la app con uvicorn y añade caché a los recursos estáticos."""
    import uvicorn
    from starlette.datastructures import Headers, MutableHeaders
    from starlette.responses import FileResponse, Response

    asgi = ft.run(main, export_asgi_app=True)
    base_gz = Path(__file__).with_name("_estaticos_gz").resolve()

    class EstaticosGzip:
        """Entrega los .gz generados en el build, sin comprimir en caliente."""

        def __init__(self, app) -> None:
            self.app = app

        async def __call__(self, scope, receive, send) -> None:
            if (
                scope["type"] == "http"
                and scope["method"] in ("GET", "HEAD")
                and base_gz.is_dir()
            ):
                ruta = scope.get("path", "").lstrip("/")
                if ruta:
                    destino = (base_gz / (ruta + ".gz")).resolve()
                    try:
                        destino.relative_to(base_gz)
                    except ValueError:
                        destino = None
                    if destino is not None and destino.is_file():
                        peticion = Headers(scope=scope)
                        if "gzip" in peticion.get("accept-encoding", "").lower():
                            stat = destino.stat()
                            etag = f'W/"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
                            cabeceras = {
                                "content-encoding": "gzip",
                                "content-type": _TIPO_ESTATICO.get(
                                    Path(ruta).suffix.lower(),
                                    "application/octet-stream",
                                ),
                                "cache-control": (
                                    "public, max-age=3600, "
                                    "stale-while-revalidate=86400"
                                ),
                                "vary": "Accept-Encoding",
                                "etag": etag,
                            }
                            if etag in peticion.get("if-none-match", ""):
                                await Response(
                                    status_code=304, headers=cabeceras
                                )(scope, receive, send)
                            else:
                                await FileResponse(
                                    destino, headers=cabeceras
                                )(scope, receive, send)
                            return
            await self.app(scope, receive, send)

    class CacheEstaticos:
        """Middleware ASGI mínimo: no bufferiza archivos grandes."""

        def __init__(self, app) -> None:
            self.app = app

        async def __call__(self, scope, receive, send) -> None:
            if scope["type"] != "http":
                await self.app(scope, receive, send)
                return

            ruta = scope.get("path", "")

            async def enviar(mensaje) -> None:
                if mensaje["type"] == "http.response.start":
                    cabeceras = MutableHeaders(scope=mensaje)
                    if ruta == "/" or ruta.endswith(".html"):
                        # El HTML debe revalidarse para recibir nuevas versiones.
                        cabeceras["Cache-Control"] = "no-cache"
                    elif _es_estatico(ruta):
                        cabeceras.setdefault(
                            "Cache-Control",
                            "public, max-age=3600, stale-while-revalidate=86400",
                        )
                await send(mensaje)

            await self.app(scope, receive, enviar)

    asgi.add_middleware(CacheEstaticos)
    asgi.add_middleware(EstaticosGzip)
    uvicorn.run(
        asgi,
        host="0.0.0.0",
        port=puerto,
        ws="websockets-sansio",
        proxy_headers=True,
        forwarded_allow_ips="*",
        log_level="info",
    )


def construir_shell(app: AppState) -> ft.Control:
    app.nav_botones.clear()
    botones = []
    for clave, texto, icono in MODULOS:
        b = ft.FilledButton(
            texto,
            icon=icono,
            bgcolor=PRIMARY,
            color=ft.Colors.WHITE,
            width=190,
            on_click=lambda e, c=clave: app.ir(c),
        )
        app.nav_botones[clave] = b
        botones.append(b)

    lateral = ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.MEDICAL_SERVICES, color=ft.Colors.WHITE, size=28),
                        ft.Column(
                            [
                                ft.Text("Farmacia26", color=ft.Colors.WHITE, size=18, weight=ft.FontWeight.BOLD),
                                ft.Text("Gestión integral", color=ft.Colors.BLUE_GREY_200, size=11),
                            ],
                            spacing=0,
                        ),
                    ],
                    spacing=10,
                ),
                ft.Container(height=2, bgcolor=ft.Colors.BLUE_GREY_200),
                ft.Text("MÓDULOS", color=ft.Colors.BLUE_GREY_300, size=11),
                ft.Column(botones, spacing=6),
            ],
            spacing=14,
            expand=True,
        ),
        bgcolor=ft.Colors.BLUE_GREY_900,
        padding=ft.Padding.symmetric(horizontal=12, vertical=18),
        width=220,
    )

    nombre_usuario = (app.usuario or {}).get("nombre", "")
    id_usuario = (app.usuario or {}).get("idusu", "")

    cabecera = ft.Container(
        content=ft.Row(
            [
                ft.Text("Sistema de gestión farmacéutica", size=16, color=PRIMARY, weight=ft.FontWeight.BOLD),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.ACCOUNT_CIRCLE, color=PRIMARY),
                        ft.Column(
                            [
                                ft.Text(nombre_usuario, size=13, weight=ft.FontWeight.BOLD),
                                ft.Text(f"Usuario: {id_usuario}", size=11, color=ft.Colors.BLUE_GREY_700),
                            ],
                            spacing=0,
                        ),
                        ft.FilledButton(
                            "Cerrar sesión",
                            icon=ft.Icons.LOGOUT,
                            bgcolor=ft.Colors.RED_700,
                            on_click=lambda e: app.cerrar_sesion(),
                        ),
                    ],
                    spacing=10,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        bgcolor=ft.Colors.WHITE,
        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
    )

    return ft.Row(
        [
            lateral,
            ft.Column([cabecera, app.contenido], expand=True, spacing=0),
        ],
        expand=True,
        spacing=0,
    )


if __name__ == "__main__":
    # En Render (o cualquier PaaS) el puerto llega por la variable PORT.
    # En ese caso se sirve siempre como web, sin ventana ni navegador local.
    puerto_render = os.getenv("PORT")
    vista = "web" if ("--web" in sys.argv or puerto_render) else None
    if vista == "web":
        # Sirve la app como web pura: sin ventana de escritorio de Flet
        # y sin abrir el navegador automáticamente.
        os.environ["FLET_FORCE_WEB_SERVER"] = "1"
    puerto = int(puerto_render) if puerto_render else (28182 if vista == "web" else 0)
    if vista == "web":
        _servir_web(puerto)
    else:
        ft.run(main, view=ft.AppView.FLET_APP)
