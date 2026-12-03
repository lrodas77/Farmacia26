"""Componentes visuales compartidos por todos los módulos (Flet 1.x)."""

from __future__ import annotations

from typing import Any, Callable, Sequence

import flet as ft

from config import COLOR_ESTADO, ESTADOS

# Paleta de la aplicación
PRIMARY = ft.Colors.BLUE_700
PRIMARY_LIGHT = ft.Colors.BLUE_50
ACCENT = ft.Colors.TEAL_700
DANGER = ft.Colors.RED_700
SUCCESS = ft.Colors.GREEN_700
WARNING = ft.Colors.ORANGE_700
MUTED = ft.Colors.BLUE_GREY_700
BACKGROUND = ft.Colors.BLUE_GREY_50
CARD = ft.Colors.WHITE


# ---------------------------------------------------------------------------
# Texto y encabezados
# ---------------------------------------------------------------------------
def titulo(texto: str, subtitulo: str = "", icono: Any = None) -> ft.Control:
    fila = ft.Row(
        [
            ft.Icon(icono, color=PRIMARY, size=30) if icono is not None else ft.Container(),
            ft.Column(
                [
                    ft.Text(texto, size=24, weight=ft.FontWeight.BOLD, color=PRIMARY),
                    ft.Text(subtitulo, size=12, color=MUTED)
                    if subtitulo
                    else ft.Container(height=0),
                ],
                spacing=2,
            ),
        ],
        spacing=12,
    )
    return ft.Column([fila, ft.Container(height=1, bgcolor=ft.Colors.BLUE_GREY_200)], spacing=10)


def etiqueta(texto: str, color: Any = MUTED, tamano: int = 12) -> ft.Text:
    return ft.Text(texto, size=tamano, color=color)


def separador(altura: float = 12) -> ft.Container:
    return ft.Container(height=altura)


# ---------------------------------------------------------------------------
# Formularios
# ---------------------------------------------------------------------------
def campo(
    label: str,
    value: Any = "",
    ancho: int = 220,
    read_only: bool = False,
    password: bool = False,
    **kwargs: Any,
) -> ft.TextField:
    return ft.TextField(
        label=label,
        value="" if value is None else str(value),
        width=ancho,
        read_only=read_only,
        password=password,
        border_radius=8,
        **kwargs,
    )


def selector(
    label: str,
    opciones: Sequence[tuple[str, str]] | dict[str, str],
    value: str | None = None,
    ancho: int = 220,
    **kwargs: Any,
) -> ft.Dropdown:
    pares = list(opciones.items()) if isinstance(opciones, dict) else list(opciones)
    return ft.Dropdown(
        label=label,
        value=value,
        width=ancho,
        options=[ft.DropdownOption(key=str(k), text=str(v)) for k, v in pares],
        **kwargs,
    )


def boton(
    texto: str,
    icono: Any = None,
    on_click: Callable | None = None,
    color: Any = PRIMARY,
    outlined: bool = False,
    ancho: int | None = None,
    disabled: bool = False,
    tooltip: str | None = None,
) -> ft.Control:
    if outlined:
        return ft.OutlinedButton(
            texto,
            icon=icono,
            on_click=on_click,
            width=ancho,
            disabled=disabled,
            tooltip=tooltip,
        )
    return ft.FilledButton(
        texto,
        icon=icono,
        on_click=on_click,
        bgcolor=color,
        width=ancho,
        disabled=disabled,
        tooltip=tooltip,
    )


def icono_boton(icono: Any, tooltip: str, on_click: Callable, color: Any = PRIMARY) -> ft.IconButton:
    return ft.IconButton(
        icon=icono,
        icon_color=color,
        tooltip=tooltip,
        on_click=on_click,
    )


def buscador(
    on_buscar: Callable,
    hint: str = "Buscar por nombre o código",
    ancho: int = 360,
    valor: str = "",
) -> tuple[ft.TextField, ft.Row]:
    """Devuelve (campo, fila) con el campo de búsqueda y su botón."""
    campo_busqueda = ft.TextField(
        label=hint,
        value=valor,
        width=ancho,
        prefix_icon=ft.Icons.SEARCH,
        on_submit=on_buscar,
        border_radius=8,
    )
    fila = ft.Row(
        [
            campo_busqueda,
            boton("Buscar", ft.Icons.SEARCH, on_buscar),
            boton("Ver todo", ft.Icons.REFRESH, lambda e: _limpiar(campo_busqueda, on_buscar), outlined=True),
        ],
        wrap=True,
        spacing=8,
    )
    return campo_busqueda, fila


def _limpiar(campo_busqueda: ft.TextField, on_buscar: Callable) -> None:
    campo_busqueda.value = ""
    on_buscar(None)


# ---------------------------------------------------------------------------
# Tablas y tarjetas
# ---------------------------------------------------------------------------
def tabla(
    columnas: Sequence[str],
    filas: Sequence[Sequence[Any]],
    anchos: Sequence[int] | None = None,
    alto: int | None = None,
) -> ft.Control:
    """Construye una DataTable con cabecera oscura y scroll horizontal."""
    cols = []
    for i, nombre in enumerate(columnas):
        cols.append(
            ft.DataColumn(
                ft.Text(nombre, color=ft.Colors.WHITE, size=12, weight=ft.FontWeight.BOLD),
                numeric=bool(anchos and i > 0 and str(columnas[i]).startswith("Importe")),
            )
        )
    filas_ctrl = []
    for fila in filas:
        celdas = []
        for valor in fila:
            contenido = valor if isinstance(valor, ft.BaseControl) else ft.Text(str(valor), size=12)
            celdas.append(ft.DataCell(contenido))
        filas_ctrl.append(ft.DataRow(cells=celdas))

    dt = ft.DataTable(
        columns=cols,
        rows=filas_ctrl,
        heading_row_color=PRIMARY,
        data_row_color=ft.Colors.WHITE,
        data_text_style=ft.TextStyle(size=12),
        column_spacing=14,
        horizontal_margin=12,
    )
    contenido = ft.Column(
        [ft.Row([dt], scroll=ft.ScrollMode.AUTO)],
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    return ft.Container(
        content=contenido,
        height=alto,
        bgcolor=CARD,
        border_radius=10,
        padding=6,
    )


def tarjeta(
    titulo_: str,
    valor: Any,
    icono: Any,
    color: Any = PRIMARY,
    subtitulo: str = "",
    ancho: int = 220,
) -> ft.Control:
    return ft.Card(
        content=ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(icono, color=color, size=26),
                            ft.Text(titulo_, size=12, color=MUTED, expand=True),
                        ],
                        spacing=8,
                    ),
                    ft.Text(str(valor), size=26, weight=ft.FontWeight.BOLD, color=color),
                    ft.Text(subtitulo, size=11, color=MUTED) if subtitulo else ft.Container(height=0),
                ],
                spacing=6,
            ),
            padding=16,
            width=ancho,
        ),
        elevation=2,
    )


def chip_estado(estado: str | None) -> ft.Control:
    codigo = (estado or "").strip().upper()
    texto = ESTADOS.get(codigo, "—")
    color = COLOR_ESTADO.get(codigo, MUTED)
    return ft.Container(
        content=ft.Text(texto, size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
        bgcolor=color,
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
    )


def panel(titulo_: str, contenido: ft.Control, expand: bool = True) -> ft.Control:
    return ft.Card(
        content=ft.Container(
            content=ft.Column(
                [ft.Text(titulo_, size=15, weight=ft.FontWeight.BOLD, color=PRIMARY), separador(6), contenido],
                spacing=4,
            ),
            padding=16,
        ),
        elevation=1,
        expand=expand,
    )


# ---------------------------------------------------------------------------
# Mensajes y diálogos
# ---------------------------------------------------------------------------
def snack(page: ft.Page, mensaje: str, error: bool = False) -> None:
    page.show_dialog(
        ft.SnackBar(
            content=ft.Text(mensaje, color=ft.Colors.WHITE),
            bgcolor=DANGER if error else SUCCESS,
        )
    )


def confirmar(
    page: ft.Page,
    titulo_: str,
    mensaje: str,
    on_aceptar: Callable,
    texto_aceptar: str = "Aceptar",
) -> None:
    def cerrar(_: Any = None) -> None:
        page.pop_dialog()

    def aceptar(_: Any = None) -> None:
        cerrar()
        on_aceptar()

    dialogo = ft.AlertDialog(
        modal=True,
        title=ft.Text(titulo_),
        content=ft.Text(mensaje),
        actions=[
            ft.TextButton("Cancelar", on_click=cerrar),
            ft.FilledButton(texto_aceptar, bgcolor=DANGER, on_click=aceptar),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.show_dialog(dialogo)


def moneda(valor: Any) -> str:
    try:
        return f"{float(valor or 0):,.2f}"
    except (TypeError, ValueError):
        return "0.00"


def fecha(valor: Any) -> str:
    return valor.isoformat() if hasattr(valor, "isoformat") else str(valor or "")
