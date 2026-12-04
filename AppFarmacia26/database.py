"""Capa de acceso a datos de Farmacia26.

Todas las inserciones y actualizaciones se realizan a través de los
procedimientos almacenados definidos en ``3-procedimientos.sql``.

No existe ningún procedimiento de eliminación en ese script; por eso
``eliminar()`` comprueba primero si el procedimiento ``sp_Eliminar...`` está
desplegado en la base y, si no es así, ejecuta un ``DELETE`` parametrizado.
De esta forma el mismo código funciona si más adelante se añaden SPs de baja.
"""

from __future__ import annotations

import datetime
import decimal
from contextlib import contextmanager
from typing import Any, Iterable, Mapping, Sequence

import pyodbc

from config import DB_TIMEOUT, connection_string


class DatabaseError(Exception):
    """Error amigable para mostrar en la interfaz."""


def _limpiar(valor: Any) -> Any:
    """Convierte tipos de pyodbc a tipos manejables por Flet/JSON."""
    if isinstance(valor, decimal.Decimal):
        return float(valor)
    return valor


def _literal(valor: Any) -> str:
    """Convierte un valor de Python en un literal T-SQL seguro."""
    if valor is None:
        return "NULL"
    if isinstance(valor, bool):
        return "1" if valor else "0"
    if isinstance(valor, (int, float, decimal.Decimal)):
        return str(valor)
    if isinstance(valor, datetime.datetime):
        return f"'{valor.isoformat(sep=' ', timespec='seconds')}'"
    if isinstance(valor, datetime.date):
        return f"'{valor.isoformat()}'"
    texto = str(valor)
    if "\x00" in texto:
        raise DatabaseError("El valor contiene un carácter no permitido.")
    # Se duplica la comilla simple; nada más puede cerrar la cadena.
    return "N'" + texto.replace("'", "''") + "'"


def _interpolar(sql: str, params: Sequence[Any]) -> str:
    """Sustituye los marcadores ``?`` por literales T-SQL.

    pyodbc prepara las sentencias con parámetros mediante ``sp_prepexec``, lo
    que añade una ida y vuelta (~140 ms). Enviar la sentencia ya armada deja
    cada consulta en un solo viaje. Los valores se escapan en ``_literal``.
    """
    if not params:
        return sql

    valores = iter(params)
    partes: list[str] = []
    i = 0
    largo = len(sql)
    while i < largo:
        caracter = sql[i]
        if caracter == "'":
            fin = i + 1
            while fin < largo:
                if sql[fin] == "'":
                    if fin + 1 < largo and sql[fin + 1] == "'":
                        fin += 2
                        continue
                    break
                fin += 1
            partes.append(sql[i : fin + 1])
            i = fin + 1
            continue
        if caracter == "[":
            fin = sql.find("]", i)
            if fin != -1:
                partes.append(sql[i : fin + 1])
                i = fin + 1
                continue
        if caracter == "?":
            try:
                partes.append(_literal(next(valores)))
            except StopIteration:
                partes.append(caracter)
            i += 1
            continue
        partes.append(caracter)
        i += 1
    return "".join(partes)


class Database:
    """Pequeño wrapper sin estado sobre pyodbc (una conexión por operación)."""

    def __init__(self, conn_str: str | None = None) -> None:
        self.conn_str = conn_str or connection_string()

    # ------------------------------------------------------------------
    # Infraestructura
    # ------------------------------------------------------------------
    def connect(self, autocommit: bool = False) -> pyodbc.Connection:
        try:
            return pyodbc.connect(
                self.conn_str, timeout=DB_TIMEOUT, autocommit=autocommit
            )
        except pyodbc.Error as exc:
            raise DatabaseError(f"No se pudo conectar a SQL Server: {exc}") from exc

    @contextmanager
    def cursor(self, commit: bool = False, autocommit: bool | None = None):
        """Abre un cursor y lo cierra limpiamente.

        Las lecturas usan ``autocommit=True``: si se abren en modo transacción
        y se cierran sin confirmar, SQL Server ejecuta un ROLLBACK que en somee
        cuesta ~280 ms **por consulta**. Con autocommit cada lectura baja de
        ~550 ms a ~140 ms. Las escrituras sí usan transacción y ``commit()``.
        """
        if autocommit is None:
            autocommit = not commit
        conn = self.connect(autocommit=autocommit)
        cur = conn.cursor()
        try:
            yield cur
            if commit:
                conn.commit()
        except pyodbc.Error as exc:
            if not autocommit:
                conn.rollback()
            raise DatabaseError(_mensaje_error(exc)) from exc
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def _filas(cur: pyodbc.Cursor) -> list[dict[str, Any]]:
        if not cur.description:
            return []
        columnas = [col[0] for col in cur.description]
        return [
            {col: _limpiar(fila[i]) for i, col in enumerate(columnas)}
            for fila in cur.fetchall()
        ]

    def probe(self) -> None:
        """Comprueba que la base esté accesible (se usa en el inicio de sesión)."""
        with self.cursor() as cur:
            cur.execute("SELECT 1")

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def fetchall(self, sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
        with self.cursor() as cur:
            cur.execute(_interpolar(sql, params))
            return self._filas(cur)

    def fetchone(self, sql: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
        filas = self.fetchall(sql, params)
        return filas[0] if filas else None

    def fetch_many(
        self, consultas: Sequence[tuple[str, Sequence[Any]]]
    ) -> list[list[dict[str, Any]]]:
        """Ejecuta varias consultas en **un solo viaje** al servidor.

        SQL Server devuelve un result set por cada SELECT separado por ``;``.
        Cada consulta cuesta una ida y vuelta de red (~140 ms desde Bolivia),
        así que agruparlas reduce el tiempo de un panel de 11 consultas de
        ~1,5 s a ~0,15 s.

        Devuelve una lista con las filas de cada consulta, en el mismo orden.
        """
        if not consultas:
            return []
        sql = _interpolar(
            "; ".join(texto for texto, _ in consultas),
            [valor for _, valores in consultas for valor in valores],
        )
        with self.cursor() as cur:
            cur.execute(sql)
            resultados: list[list[dict[str, Any]]] = []
            while True:
                resultados.append(self._filas(cur))
                if not cur.nextset():
                    break
            return resultados

    def scalar(self, sql: str, params: Sequence[Any] = ()) -> Any:
        fila = self.fetchone(sql, params)
        if not fila:
            return None
        return _limpiar(next(iter(fila.values())))

    def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        with self.cursor(commit=True) as cur:
            cur.execute(_interpolar(sql, params))
            return cur.rowcount

    # ------------------------------------------------------------------
    # Procedimientos almacenados (script 3-procedimientos.sql)
    # ------------------------------------------------------------------
    @staticmethod
    def _sql_sp(nombre: str, params: Sequence[Any]) -> str:
        marcadores = ", ".join("?" for _ in params)
        return f"EXEC dbo.{nombre} {marcadores}".strip()

    def sp(self, nombre: str, *params: Any) -> int:
        """Ejecuta un procedimiento almacenado y confirma la transacción."""
        return self.execute(self._sql_sp(nombre, params), params)

    def sp_insert(self, nombre: str, *params: Any) -> int | None:
        """Ejecuta un SP de inserción y devuelve el identity generado.

        ``SET NOCOUNT ON`` evita los contadores de filas intermedios y permite
        leer ``@@IDENTITY`` como primer (y único) result set. Se mantiene
        @@IDENTITY porque el INSERT ocurre dentro del procedimiento y
        SCOPE_IDENTITY() devolvería NULL en el ámbito de esta consulta.
        """
        sql = (
            "SET NOCOUNT ON; "
            + self._sql_sp(nombre, params)
            + "; SELECT CAST(@@IDENTITY AS int) AS NewId;"
        )
        with self.cursor(commit=True) as cur:
            cur.execute(_interpolar(sql, params))
            fila = cur.fetchone()
            return int(fila[0]) if fila and fila[0] is not None else None

    def cargar_productos_json(self, productos_json: str) -> int:
        """Carga productos con el SP de carga masiva (7-CargaMaxiva.sql).

        El procedimiento devuelve un result set con la columna
        ``ProductosCargados`` y realiza la inserción en una transacción.
        """
        with self.cursor(commit=True) as cur:
            cur.execute(
                "EXEC dbo.sp_CargarProductosMasivos @ProductosJson = "
                + _literal(productos_json)
            )
            fila = cur.fetchone()
            if not fila or fila[0] is None:
                raise DatabaseError("El procedimiento no devolvió el total cargado.")
            return int(fila[0])

    def sp_exists(self, nombre: str) -> bool:
        return bool(
            self.scalar(
                "SELECT 1 FROM sys.procedures WHERE name = ? AND schema_id = SCHEMA_ID('dbo')",
                (nombre,),
            )
        )

    def eliminar(
        self,
        nombre_sp: str,
        tabla: str,
        where_sql: str,
        params: Sequence[Any],
        sp_params: Sequence[Any] | None = None,
    ) -> int:
        """Elimina un registro usando SP si existe; si no, DELETE parametrizado."""
        if self.sp_exists(nombre_sp):
            valores = tuple(sp_params if sp_params is not None else params)
            return self.sp(nombre_sp, *valores)
        return self.execute(f"DELETE FROM dbo.{tabla} WHERE {where_sql}", params)

    # ------------------------------------------------------------------
    # Utilidades varias
    # ------------------------------------------------------------------
    @staticmethod
    def like(texto: str | None) -> str:
        """ Patrón LIKE seguro para búsquedas por nombre/código. """
        return f"%{'' if texto is None else texto.strip()}%"

    @staticmethod
    def as_dict(fila: Mapping[str, Any] | None) -> dict[str, Any]:
        return dict(fila) if fila else {}


def _mensaje_error(exc: pyodbc.Error) -> str:
    """Extrae el mensaje SQL Server más legible posible."""
    partes: Iterable[Any] = getattr(exc, "args", [exc])
    mensajes = [str(p).strip() for p in partes if str(p).strip()]
    mensaje = mensajes[-1] if mensajes else str(exc)
    # Los errores de THROW suelen llegar como "[SQL Server] ...".
    return mensaje.replace("[SQL Server]", "").strip() or "Error de base de datos"
