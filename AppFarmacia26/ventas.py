"""Módulo: Ventas (formulario maestro-detalle).

La lógica común vive en ``documento_base.py``; aquí se define la configuración
específica de ventas: SPs, tablas, búsqueda de productos y validación de stock.
"""

from __future__ import annotations

import flet as ft

from app_state import AppState
from documento_base import construir_vista as construir_documento

CONFIG = {
    "titulo": "Ventas",
    "subtitulo": "Registro, aprobación y anulación de ventas con detalle por producto",
    "icono": ft.Icons.POINT_OF_SALE,
    "nombre": "venta",
    "tabla": "venta",
    "detalle": "ventadetalle",
    "idcol": "idventa",
    "fechacol": "fechav",
    "sp_insert": "sp_InsertarVenta",
    "sp_update": "sp_ActualizarVenta",
    "sp_det_insert": "sp_InsertarVentaDetalle",
    "sp_det_update": "sp_ActualizarVentaDetalle",
    "sp_eliminar": "sp_EliminarVenta",
    "sp_det_eliminar": "sp_EliminarVentaDetalle",
    "columnas_detalle": ["ID", "Código", "Producto", "Cant.", "Precio", "Subimporte", "Acciones"],
    "con_vencimiento": False,
    "validar_stock": True,
}


def construir_vista(app: AppState) -> ft.Control:
    return construir_documento(app, CONFIG)
