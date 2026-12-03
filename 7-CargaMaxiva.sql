/* ============================================================================
   7-CargaMaxiva.sql
   Carga masiva de productos a FARMACIA26.dbo.producto desde archivos
   Excel (.xls/.xlsx/.xlsm), CSV (.csv) o texto (.txt).

   El archivo debe tener las columnas:
       CODIGO, NOMBRE, STOCK, PRECIOU, COMPOSICION, IDLINEA
   (IDPRODUCTO no se incluye: SQL Server lo genera automáticamente).

   Uso:
       EXEC dbo.sp_CargarProductosMasivos
            @RutaArchivo = 'C:\ruta\productos.xlsx',
            @Hoja = 'Productos';   -- solo para Excel

       EXEC dbo.sp_CargarProductosMasivos
            @RutaArchivo = 'C:\ruta\productos.csv',
            @Separador = ',';

       -- La app envía los registros ya leídos del Excel/CSV/TXT como JSON:
       EXEC dbo.sp_CargarProductosMasivos @ProductosJson = N'[{...}]';
   ============================================================================ */

USE FARMACIA26;
GO

/* OPENROWSET con el proveedor de Excel requiere esta opción del servidor. */
EXEC sp_configure 'show advanced options', 1;
RECONFIGURE;
GO

EXEC sp_configure 'Ad Hoc Distributed Queries', 1;
RECONFIGURE;
GO

IF OBJECT_ID('dbo.sp_CargarProductosMasivos', 'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_CargarProductosMasivos;
GO

CREATE PROCEDURE dbo.sp_CargarProductosMasivos
    @RutaArchivo        nvarchar(4000) = NULL,
    @Hoja               nvarchar(128) = 'Productos',
    @Separador          nvarchar(5)   = ',',
    @ConEncabezado      bit           = 1,
    @ProductosJson      nvarchar(max) = NULL,
    @ProductosCargados  int           = NULL OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @sql            nvarchar(max);
    DECLARE @extension4     nvarchar(5);
    DECLARE @extension5     nvarchar(5);
    DECLARE @primerFila     int;
    DECLARE @mensaje        nvarchar(4000);
    DECLARE @qRuta          nvarchar(max);
    DECLARE @qConexion      nvarchar(max);
    DECLARE @qConsulta      nvarchar(max);
    DECLARE @qSeparador     nvarchar(max);

    BEGIN TRY
        IF ISNULL(@RutaArchivo, N'') = '' AND ISNULL(@ProductosJson, N'') = ''
            THROW 50001, 'Debe indicar la ruta del archivo o el JSON de productos.', 1;

        SET @RutaArchivo = ISNULL(LTRIM(RTRIM(@RutaArchivo)), N'');
        SET @Hoja = NULLIF(LTRIM(RTRIM(ISNULL(@Hoja, 'Productos'))), '');
        SET @Separador = NULLIF(LTRIM(RTRIM(ISNULL(@Separador, ','))), '');

        IF @Separador IS NULL
            SET @Separador = ',';

        /* Se quita el '$' si el usuario escribió la hoja como 'Productos$'. */
        SET @Hoja = REPLACE(ISNULL(@Hoja, 'Productos'), '$', '');

        CREATE TABLE #Productos
        (
            CODIGO      nvarchar(10),
            NOMBRE      nvarchar(50),
            STOCK       nvarchar(50),
            PRECIOU     nvarchar(50),
            COMPOSICION nvarchar(100),
            IDLINEA     nvarchar(50)
        );

        /* ---------------------------------------------------------------- */
        /* 1) Leer los productos: desde JSON (app) o desde el archivo       */
        /* ---------------------------------------------------------------- */
        IF ISNULL(@ProductosJson, N'') <> ''
        BEGIN
            INSERT INTO #Productos
                (CODIGO, NOMBRE, STOCK, PRECIOU, COMPOSICION, IDLINEA)
            SELECT
                JSON_VALUE(d.value, '$.CODIGO'),
                JSON_VALUE(d.value, '$.NOMBRE'),
                JSON_VALUE(d.value, '$.STOCK'),
                JSON_VALUE(d.value, '$.PRECIOU'),
                JSON_VALUE(d.value, '$.COMPOSICION'),
                JSON_VALUE(d.value, '$.IDLINEA')
            FROM OPENJSON(@ProductosJson) AS d;
        END
        ELSE
        BEGIN
            SET @extension4 = LOWER(RIGHT(@RutaArchivo, 4));   /* .xls .csv .txt */
            SET @extension5 = LOWER(RIGHT(@RutaArchivo, 5));   /* .xlsx .xlsm .xlsb */

            IF @extension5 IN ('.xlsx', '.xlsm', '.xlsb') OR @extension4 = '.xls'
        BEGIN
            SET @qRuta = N'''' + REPLACE(@RutaArchivo, '''', '''''') + N'''';
            SET @qConexion = N'''Excel 12.0 Xml;HDR=YES;IMEX=1;Database='
                             + REPLACE(@RutaArchivo, '''', '''''') + N'''';
            SET @qConsulta = N'''SELECT * FROM [' + REPLACE(@Hoja, '''', '''''') + N'$]''';

            SET @sql = N'
                INSERT INTO #Productos
                    (CODIGO, NOMBRE, STOCK, PRECIOU, COMPOSICION, IDLINEA)
                SELECT
                    LTRIM(RTRIM(CAST(CODIGO AS nvarchar(10)))),
                    LTRIM(RTRIM(CAST(NOMBRE AS nvarchar(50)))),
                    LTRIM(RTRIM(CAST(STOCK AS nvarchar(50)))),
                    LTRIM(RTRIM(CAST(PRECIOU AS nvarchar(50)))),
                    LTRIM(RTRIM(CAST(COMPOSICION AS nvarchar(100)))),
                    LTRIM(RTRIM(CAST(IDLINEA AS nvarchar(50))))
                FROM OPENROWSET(
                    ''Microsoft.ACE.OLEDB.12.0'',
                    ' + @qConexion + N',
                    ' + @qConsulta + N'
                );';

            EXEC sp_executesql @sql;
        END
        ELSE IF @extension4 IN ('.csv', '.txt')
        BEGIN
            SET @qRuta = N'''' + REPLACE(@RutaArchivo, '''', '''''') + N'''';
            SET @qSeparador = N'''' + REPLACE(@Separador, '''', '''''') + N'''';
            SET @primerFila = CASE WHEN @ConEncabezado = 1 THEN 2 ELSE 1 END;

            SET @sql = N'
                BULK INSERT #Productos
                FROM ' + @qRuta + N'
                WITH (
                    FORMAT        = ''CSV'',
                    FIELDQUOTE    = ''"'',
                    FIELDTERMINATOR = ' + @qSeparador + N',
                    ROWTERMINATOR   = ''0x0a'',
                    FIRSTROW        = ' + CAST(@primerFila AS nvarchar(5)) + N',
                    CODEPAGE        = ''65001'',
                    TABLOCK
                );';

            EXEC sp_executesql @sql;
        END
        ELSE
        BEGIN
            SET @mensaje = N'Formato de archivo no soportado: ' + @RutaArchivo
                           + N'. Use .xlsx, .xls, .csv o .txt.';
            THROW 50002, @mensaje, 1;
        END;
        END;

        IF NOT EXISTS (SELECT 1 FROM #Productos)
            THROW 50003, 'El archivo no contiene filas de productos.', 1;

        /* Normalización: espacios, vacíos numéricos y textos opcionales. */
        UPDATE #Productos
        SET CODIGO      = LTRIM(RTRIM(REPLACE(REPLACE(CODIGO, CHAR(13), N''), CHAR(10), N''))),
            NOMBRE      = LTRIM(RTRIM(REPLACE(REPLACE(NOMBRE, CHAR(13), N''), CHAR(10), N''))),
            STOCK       = ISNULL(NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(STOCK, CHAR(13), N''), CHAR(10), N''))), N''), N'0'),
            PRECIOU     = ISNULL(NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(PRECIOU, CHAR(13), N''), CHAR(10), N''))), N''), N'0'),
            COMPOSICION = NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(COMPOSICION, CHAR(13), N''), CHAR(10), N''))), N''),
            IDLINEA     = NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(IDLINEA, CHAR(13), N''), CHAR(10), N''))), N'');

        /* ---------------------------------------------------------------- */
        /* 2) Validar los datos antes de insertar                           */
        /* ---------------------------------------------------------------- */
        IF EXISTS (SELECT 1 FROM #Productos
                   WHERE CODIGO IS NULL OR NOMBRE IS NULL
                      OR LTRIM(RTRIM(CODIGO)) = '' OR LTRIM(RTRIM(NOMBRE)) = '')
        BEGIN
            SELECT TOP 1 @mensaje = N'Fila ' + CAST(ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS nvarchar(10))
                                   + N': CODIGO y NOMBRE son obligatorios.'
            FROM #Productos
            WHERE CODIGO IS NULL OR NOMBRE IS NULL
               OR LTRIM(RTRIM(CODIGO)) = '' OR LTRIM(RTRIM(NOMBRE)) = '';
            THROW 50004, @mensaje, 1;
        END;

        IF EXISTS (SELECT 1 FROM #Productos
                   WHERE LEN(CODIGO) > 10 OR LEN(NOMBRE) > 50
                      OR LEN(ISNULL(COMPOSICION, N'')) > 100)
            THROW 50005, 'Hay valores que superan el tamaño permitido (CODIGO 10, NOMBRE 50, COMPOSICION 100).', 1;

        IF EXISTS (SELECT 1 FROM #Productos
                   WHERE TRY_CAST(REPLACE(STOCK, ',', '.') AS decimal(12,2)) IS NULL
                      OR TRY_CAST(REPLACE(STOCK, ',', '.') AS decimal(12,2)) < 0
                      OR TRY_CAST(REPLACE(PRECIOU, ',', '.') AS decimal(12,2)) IS NULL
                      OR TRY_CAST(REPLACE(PRECIOU, ',', '.') AS decimal(12,2)) < 0)
            THROW 50006, 'STOCK y PRECIOU deben ser números mayores o iguales que cero.', 1;

        IF EXISTS (SELECT 1 FROM #Productos p
                   WHERE NULLIF(LTRIM(RTRIM(p.IDLINEA)), '') IS NOT NULL
                     AND TRY_CAST(p.IDLINEA AS int) IS NULL)
            THROW 50007, 'IDLINEA debe ser un número entero.', 1;

        IF EXISTS (SELECT 1 FROM #Productos p
                   LEFT JOIN dbo.linea l ON l.idlinea = TRY_CAST(p.IDLINEA AS int)
                   WHERE NULLIF(LTRIM(RTRIM(p.IDLINEA)), '') IS NOT NULL
                     AND l.idlinea IS NULL)
            THROW 50008, 'IDLINEA no existe en la tabla dbo.linea.', 1;

        /* ---------------------------------------------------------------- */
        /* 3) Insertar en producto dentro de una transacción                */
        /* ---------------------------------------------------------------- */
        BEGIN TRANSACTION;

        INSERT INTO dbo.producto
            (codigo, nombre, stock, precioU, composicion, idlinea)
        SELECT
            LTRIM(RTRIM(CODIGO)),
            LTRIM(RTRIM(NOMBRE)),
            CAST(ROUND(ISNULL(TRY_CAST(REPLACE(STOCK, ',', '.') AS decimal(12,2)), 0), 0) AS smallint),
            CAST(ISNULL(TRY_CAST(REPLACE(PRECIOU, ',', '.') AS decimal(12,2)), 0) AS smallmoney),
            NULLIF(LTRIM(RTRIM(COMPOSICION)), N''),
            TRY_CAST(NULLIF(LTRIM(RTRIM(IDLINEA)), '') AS int)
        FROM #Productos;

        SET @ProductosCargados = @@ROWCOUNT;

        COMMIT TRANSACTION;

        SELECT ISNULL(@ProductosCargados, 0) AS ProductosCargados;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
