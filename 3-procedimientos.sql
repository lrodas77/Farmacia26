use farmacia26
go  

------------LInea---------------
create procedure sp_InsertarLinea @nom varchar(20) AS
	 insert into linea(nombre) values (@nom)
go 

create procedure sp_ActualizarLinea @nom varchar(20),@id int as
     update linea set nombre=@nom where idlinea =@id  
go 
	 	
------------Producto---------------
create procedure sp_InsertarProducto 
	@cod varchar(10),@nombre varchar(50),
	@stock smallint, @precioU smallmoney,
	@composicion varchar(100),@linea int  AS

  iNSERT INTO PRODUCTO(CODIGO,NOMBRE,STOCK,PRECIOu,composicion,IDLINEA)
  VALUES (@COD,@nombre,@stock,@preciou,@composicion,@linea)
go  

create procedure sp_ActualizarProducto 
	@cod varchar(10),@nombre varchar(50),
	@stock smallint, @precioU smallmoney,
	@composicion varchar(100),@linea int,@id int AS

	Update Producto set codigo=@cod,nombre=@nombre,stock=@stock, 
	       precioU=@precioU,composicion=@composicion,idlinea=@linea where idproducto=@id	
go 

---------------Venta --------------

create procedure sp_InsertarVenta 
	@fechav date,@importe smallmoney,
	@estado char(1),@idusu varchar(10) AS

  iNSERT INTO VENTA(FECHAV,IMPORTE,ESTADO,IDUSU)
  VALUES (@fechav,@importe,@estado,@idusu)
go

create procedure sp_ActualizarVenta 
	@fechav date,@importe smallmoney,
	@estado char(1),@idusu varchar(10),@id int AS

	Update Venta set fechav=@fechav,importe=@importe, 
	       estado=@estado,idusu=@idusu where idventa=@id
go
-------------- Compra --------------
create procedure sp_InsertarCompra
	@fechac DATE,@importe smallmoney,
	@estado char(1),@idusu varchar(10) AS

  iNSERT INTO COMPRA(FECHAC,IMPORTE,ESTADO,IDUSU)
  VALUES (@fechac,@importe,@estado,@idusu)	
GO

create procedure sp_ActualizarCompra 
	@fechac date,@importe smallmoney,
	@estado char(1),@idusu varchar(10),@id int AS

	Update Compra set fechac=@fechac,importe=@importe, 
	       estado=@estado,idusu=@idusu where idcompra=@id
go

------------- VentaDetalle --------------
create procedure sp_InsertarVentaDetalle
	@idproducto int,@idventa int,
	@cantidad smallint,@preciou smallmoney AS

  iNSERT INTO VENTADETALLE(IDPRODUCTO,IDVENTA,CANTIDAD,PRECIOU)
  VALUES (@idproducto,@idventa,@cantidad,@preciou)
go

create procedure sp_ActualizarVentaDetalle
	@idproducto int,@idventa int,
	@cantidad smallint,@preciou smallmoney,
	@idproducto_nuevo int = null AS

	-- @idproducto es la clave original (WHERE); @idproducto_nuevo permite
	-- cambiar el producto de la línea sin perder el registro.
	Update VentaDetalle set idproducto=ISNULL(@idproducto_nuevo,@idproducto),
	       cantidad=@cantidad,preciou=@preciou
	where idproducto=@idproducto and idventa=@idventa
go 

------------- CompraDetalle --------------
create procedure sp_InsertarCompraDetalle
	@idproducto int,@idcompra int,
	@cantidad smallint,@preciou smallmoney,
	@fechav date AS

  iNSERT INTO COMPRADETALLE(IDPRODUCTO,IDCOMPRA,CANTIDAD,PRECIOU,fechav)
  VALUES (@idproducto,@idcompra,@cantidad,@preciou,@fechav)	
go

create procedure sp_ActualizarCompraDetalle
	@idproducto int,@idcompra int,
	@cantidad smallint,@preciou smallmoney,
	@fechav date, @idproducto_nuevo int = null AS

	-- @idproducto es la clave original (WHERE); @idproducto_nuevo permite
	-- cambiar el producto de la línea sin perder el registro.
	Update CompraDetalle set idproducto=ISNULL(@idproducto_nuevo,@idproducto),
	       cantidad=@cantidad,preciou=@preciou,fechav=@fechav
	where idproducto=@idproducto and idcompra=@idcompra
go	


------------- usuario --------------
create procedure sp_InsertarUsuario
	@idusu varchar(10),@nombre varchar(50),
	@clave varchar(20),@estado char(1) AS

  iNSERT INTO USUARIO(IDUSU,NOMBRE,CLAVE,ESTADO)
  VALUES (@idusu,@nombre,@clave,@estado)
go

create procedure sp_ActualizarUsuario
	@idusu varchar(10),@nombre varchar(50),
	@clave varchar(20),@estado char(1) AS

	Update Usuario set nombre=@nombre,clave=@clave,estado=@estado where idusu=@idusu
go


