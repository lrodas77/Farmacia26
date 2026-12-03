"""Módulo: Compras (formulario maestro-detalle).

La lógica común vive en ``documento_base.py``; aquí se define la configuración
específica de compras: SPs, tablas, fecha de vencimiento por línea y generación
automática de lotes al aprobar (trigger ``dis_generarlotes`` de ``4-Negocio.sql``).
"""

from __future__ import annotations

import flet as ft

from app_state import AppState
from documento_base import construir_vista as construir_documento

CONFIG = {
    "titulo": "Compras",
    "subtitulo": "Registro, aprobación y anulación de compras con detalle y vencimientos",
    "icono": ft.Icons.LOCAL_SHIPPING,
    "nombre": "compra",
    "tabla": "compra",
    "detalle": "compradetalle",
    "idcol": "idcompra",
    "fechacol": "fechac",
    "sp_insert": "sp_InsertarCompra",
    "sp_update": "sp_ActualizarCompra",
    "sp_det_insert": "sp_InsertarCompraDetalle",
    "sp_det_update": "sp_ActualizarCompraDetalle",
    "sp_eliminar": "sp_EliminarCompra",
    "sp_det_eliminar": "sp_EliminarCompraDetalle",
    "columnas_detalle": ["ID", "Código", "Producto", "Cant.", "Precio", "Subimporte", "Vence", "Acciones"],
    "con_vencimiento": True,
    "validar_stock": False,
}


def construir_vista(app: AppState) -> ft.Control:
    return construir_documento(app, CONFIG)
