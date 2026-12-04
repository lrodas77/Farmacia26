# Farmacia26 — Aplicación web con Flet

Aplicación de escritorio/web construida con **Flet 1.x** y **pyodbc** sobre la base de datos SQL Server `FARMACIA26`.

## Estructura

| Archivo | Contenido |
|---|---|
| `main.py` | Punto de entrada, ventana, menú lateral y navegación |
| `app_state.py` | Estado compartido (usuario, sesión, módulo activo) |
| `config.py` | Cadena de conexión y constantes |
| `database.py` | Capa de datos: consultas y llamadas a procedimientos almacenados |
| `ui.py` | Componentes visuales reutilizables |
| `login.py` | Inicio de sesión |
| `dashboard.py` | Panel principal con operaciones del día |
| `productos.py` | Gestión de productos (incluye carga masiva desde archivo) |
| `carga_masiva.py` | Lectura de Excel/CSV/TXT y llamada al SP de carga masiva |
| `compras.py` | Compras (maestro-detalle) |
| `ventas.py` | Ventas (maestro-detalle) |
| `documento_base.py` | Lógica compartida de los formularios maestro-detalle |
| `usuarios.py` | Gestión de usuarios |
| `lotes.py` | Gestión de lotes |
| `reportes/` | Módulo Reportes del sistema (un archivo por reporte) |
| `reportes/__init__.py` | Lista de reportes y panel de navegación |
| `reportes/comun.py` | Rango de fechas, resúmenes y utilidades compartidas |
| `reportes/productos_mas_vendidos.py` | Ranking de productos vendidos |
| `reportes/listado_ventas.py` | Ventas por rango de fechas |
| `reportes/listado_compras.py` | Compras por rango de fechas |
| `reportes/utilidades_diarias.py` | Ingresos, costo y utilidad por día |
| `reportes/productos_agotarse.py` | Productos con stock menor a 10 |
| `reportes/productos_vencerse.py` | Lotes con stock que vencen en 30 días |

## Instalación y ejecución

```powershell
cd "F:\PROYECTOS DE BD\FARMACIA2026\AppFarmacia26"
python -m pip install -r requirements.txt
python main.py          # aplicación nativa
python main.py --web    # aplicación web en el navegador
```

### Conexión a SQL Server

Por defecto se usa `localhost`, base `FARMACIA26`, autenticación integrada de Windows y el driver ODBC 18. Se puede cambiar sin editar el código:

```powershell
$env:FARMACIA_DB_SERVER = "MI-SERVIDOR"
$env:FARMACIA_DB_USER   = "sa"          # vacío = Windows Auth
$env:FARMACIA_DB_PASSWORD = "mi-clave"
$env:FARMACIA_DB_DRIVER = "ODBC Driver 17 for SQL Server"
python main.py
```

**Acceso inicial:** `admin` / `admin` (según `5-inserciones.SQL`).

## Procedimientos almacenados utilizados

Las altas y modificaciones llaman a los SP del script `3-procedimientos.sql`:

- `sp_InsertarProducto`, `sp_ActualizarProducto`
- `sp_CargarProductosMasivos` (carga masiva; script `7-CargaMaxiva.sql`)
- `sp_InsertarLinea`, `sp_ActualizarLinea`
- `sp_InsertarUsuario`, `sp_ActualizarUsuario`
- `sp_InsertarVenta`, `sp_ActualizarVenta`
- `sp_InsertarCompra`, `sp_ActualizarCompra`
- `sp_InsertarVentaDetalle`, `sp_ActualizarVentaDetalle`
- `sp_InsertarCompraDetalle`, `sp_ActualizarCompraDetalle`

Aprobación y anulación usan `sp_ActualizarVenta` / `sp_ActualizarCompra` cambiando el campo `estado`, de modo que se disparan los triggers de `4-Negocio.sql` (generación de lotes en compras y descuento de stock en ventas).

El script 3 **no contiene procedimientos de eliminación**. `Database.eliminar()` comprueba en `sys.procedures` si existe un SP `sp_Eliminar...`; si no existe, ejecuta un `DELETE` parametrizado. Lo mismo ocurre con los lotes, que no tienen SPs propios en el script.

## Carga masiva de productos

En el panel de **Productos** hay una sección *Carga masiva de productos*:
se selecciona un archivo **Excel, CSV o TXT** y se pulsa **Cargar desde Archivo**.
La app lee el archivo (`carga_masiva.py`) y envía los registros al procedimiento
`dbo.sp_CargarProductosMasivos`, que los inserta en `dbo.producto` dentro de una
transacción. Si alguna fila no cumple las validaciones, no se inserta nada.

Columnas requeridas (en este orden para CSV/TXT; por nombre para Excel):

```
CODIGO, NOMBRE, STOCK, PRECIOU, COMPOSICION, IDLINEA
```

`IDPRODUCTO` no se incluye porque es una columna de identidad. En Excel se usa
por defecto la hoja `Productos` (campo opcional *Hoja (Excel)*). En CSV/TXT se
usa coma como separador; el SP también admite `@Separador` si se llama desde SQL.

El procedimiento también puede leer archivos directamente desde el servidor:

```sql
EXEC dbo.sp_CargarProductosMasivos @RutaArchivo = 'C:\ruta\productos.csv';
```

Para Excel, la lectura directa con `OPENROWSET` requiere que el proveedor ACE
esté disponible para la cuenta del servicio de SQL Server; por eso la app envía
los datos como JSON (`@ProductosJson`) y funciona sin esa dependencia.

## Reglas de Aprobar / Anular

| Estado | Botón Aprobar | Botón Anular |
|---|---|---|
| `R` Revisión | Habilitado | Deshabilitado |
| `A` Aprobado | Deshabilitado | Habilitado |
| `X` Anulado | Deshabilitado | Deshabilitado |

Además, mientras el documento no esté en revisión se bloquean la cabecera y las líneas para proteger la integridad de los datos.

## Reportes del sistema

El menú lateral incluye el módulo **Reportes**, con la lista de reportes a la
izquierda y el resultado a la derecha:

| Reporte | Parámetros | Contenido |
|---|---|---|
| Productos más vendidos | Desde / Hasta | Ranking por cantidad e importe (solo ventas aprobadas) |
| Listado de ventas | Desde / Hasta | Ventas con fecha, usuario, importe y estado |
| Listado de compras | Desde / Hasta | Compras con fecha, usuario, importe y estado |
| Utilidades diarias | Desde / Hasta | Ingreso, costo estimado y utilidad por día |
| Productos a agotarse | — | Productos con stock menor a 10 |
| Productos a vencerse | — | Lotes con stock que vencen en los próximos 30 días |

Cada reporte está en su propio archivo dentro de `reportes/` y expone
`TITULO`, `SUBTITULO`, `ICONO` y `construir_vista(app)`. Para agregar uno
nuevo basta crear el archivo y añadirlo a `REPORTES` en
`reportes/__init__.py`.

## Búsquedas

Todos los módulos incluyen un buscador por nombre o código:

- Productos: código o nombre.
- Usuarios: ID o nombre.
- Lotes: N° de lote, código o nombre del producto.
- Ventas/Compras: N° de documento, ID o nombre de usuario; en el detalle se busca el producto por código o nombre.

## Notas de negocio

- Al aprobar una **compra**, el trigger `dis_generarlotes` crea los lotes automáticamente.
- Al aprobar una **venta**, el trigger `dis_DisminuirStockLote` descuenta el stock por FIFO de lotes.
- El importe de cabecera se recalcula solo mediante los triggers de detalle. Por eso no se permite quitar la última línea de una venta; para descartarla, elimine el documento vacío o anúlelo.
- Los triggers no revierten el stock al anular; ese comportamiento depende de `4-Negocio.sql`.

## Despliegue en Render

El repositorio incluye `Dockerfile` (driver ODBC 18 + Flet web) y `render.yaml`
para crear el servicio web. La app detecta automáticamente la variable `PORT`
de Render y se sirve como web pura en `0.0.0.0`.

Archivos de despliegue:

| Archivo | Contenido |
|---|---|
| `Dockerfile` / `.dockerignore` | Imagen Python 3.12 con `msodbcsql18` y la app |
| `render.yaml` | Blueprint de Render: servicio Docker, plan free y variables |
| `scripts/inicializar_bd.py` | Crea tablas, restricciones, SPs, triggers y el usuario `admin` |

### 1. Inicializar la base remota (una sola vez)

Con las credenciales de somee.com en variables de entorno:

```powershell
$env:FARMACIA_DB_SERVER   = "farmacia26.mssql.somee.com"
$env:FARMACIA_DB_NAME     = "farmacia26"
$env:FARMACIA_DB_USER     = "lrodas_SQLLogin_1"
$env:FARMACIA_DB_PASSWORD = "******"
$env:FARMACIA_DB_ENCRYPT  = "yes"
python scripts/inicializar_bd.py --datos-demo
```

El script es idempotente: si las tablas ya existen conserva los datos y solo
recrea procedimientos y triggers. `--datos-demo` siembra 4 líneas y 4 productos
cuando la tabla `linea` está vacía.

### 2. Variables de entorno en Render

| Variable | Valor |
|---|---|
| `FARMACIA_DB_SERVER` | `farmacia26.mssql.somee.com` |
| `FARMACIA_DB_NAME` | `farmacia26` |
| `FARMACIA_DB_USER` | usuario SQL de somee |
| `FARMACIA_DB_PASSWORD` | contraseña SQL de somee (secreto) |
| `FARMACIA_DB_DRIVER` | `ODBC Driver 18 for SQL Server` |
| `FARMACIA_DB_ENCRYPT` | `yes` |
| `FARMACIA_DB_TRUST_CERT` | `yes` |
| `FARMACIA_DB_TIMEOUT` | `30` |

`render.yaml` ya declara estas variables; las credenciales se piden al crear el
Blueprint y nunca se guardan en el repositorio.

### 3. Crear el servicio

1. Subir el repositorio a GitHub (cuenta `lrodas77`).
2. En Render: **New → Blueprint**, conectar el repositorio y aplicar `render.yaml`.
3. Introducir usuario y contraseña de somee cuando Render los solicite.
4. Esperar el build y abrir la URL `https://farmacia26.onrender.com`.

> En el plan free el servicio se suspende tras unos minutos de inactividad; la
> primera petición después de ese periodo tarda en responder mientras arranca.
> El login inicial es `admin` / `admin`; cámbielo desde **Usuarios**.

## Rendimiento y caché

La app se sirve con uvicorn (ASGI) para poder añadir cabeceras de caché a los
recursos de Flutter. Medidas aplicadas:

| Medida | Efecto |
|---|---|
| `Cache-Control` de 1 hora en `/main.dart.js`, `/canvaskit/*`, `/assets/*` e iconos | El navegador y el CDN de Render reutilizan el motor (~6 MB) en visitas repetidas |
| `stale-while-revalidate=86400` | Se sirve la copia cacheada mientras se actualiza en segundo plano |
| `no-cache` solo en el HTML | Las nuevas versiones de la app se ven al recargar |
| gzip/brotli del servidor y del CDN | `main.dart.js` pasa de 12 MB a ~3 MB |
| `pandas` con importación diferida | El arranque no carga pandas hasta usar la carga masiva |
| `compileall` en la imagen Docker | Menos tiempo de importación de módulos |
| `MALLOC_ARENA_MAX=2` | Menor consumo de memoria en la instancia de 512 MB |
| Workflow `.github/workflows/keep-alive.yml` | Ping cada 5 minutos para evitar el apagado por inactividad del plan free |

Para cambiar la URL del ping, edita la línea de `curl` en
`.github/workflows/keep-alive.yml`. El workflow se puede ejecutar a mano desde
la pestaña **Actions** del repositorio (`workflow_dispatch`).

> Si el tráfico o la latencia lo justifican, el plan **Starter** ($7/mes)
> elimina el apagado por inactividad y asigna 0.5 CPU en lugar de 0.1 CPU.
