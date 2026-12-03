use Farmacia26
go


delete from ventadetalle
go
delete from compradetalle
go
delete from producto
go
delete from Venta
go
delete from compra
go 
delete from LInea
go

DBCC CHECKIDENT ('Linea', RESEED, 1);
DBCC CHECKIDENT ('Producto', RESEED, 1);
DBCC CHECKIDENT ('Venta', RESEED, 1);
DBCC CHECKIDENT ('Compra', RESEED, 1);
go

exec sp_insertarusuario 'admin','Administrador','admin','A'   
go

exec sp_InsertarLInea 'Bago'
exec sp_InsertarLInea 'China'
exec sp_InsertarLInea 'Indu'
exec sp_InsertarLInea 'Terbol'
go

exec sp_InsertarProducto 'PA_001','Paracetamol tableta 500 mg',0,1,'Paracetamol',2
exec sp_InsertarProducto 'PA_002','Ibuprofeno Tab 600 mg',0,1,'Ibuprofeno',1
exec sp_InsertarProducto 'CAP_003','Refrianex',0,1,'Paracetamol,Antialergico',3    
exec sp_InsertarProducto 'GOT_004','Arocarbol',0,1,'Yerba natural,bicarbonato',4
go

exec sp_InsertarCompra '2024-06-01',0,'R','admin'
exec sp_InsertarCompra '2024-06-02',0,'R','admin'
exec sp_InsertarCompra '2024-06-03',0,'R','admin'
go

exec sp_InsertarCompraDetalle 1,1,10,5,null
exec sp_InsertarCompraDetalle 2,1,5,10,null
exec sp_InsertarCompraDetalle 3,2,20,15,null
exec sp_InsertarCompraDetalle 4,3,10,5,null
go

exec sp_InsertarVenta '2024-06-01',0,'R','admin'
exec sp_InsertarVenta '2024-06-02',0,'R','admin'
exec sp_InsertarVenta '2024-06-03',0,'R','admin'
go

exec sp_InsertarVentaDetalle 1,1,10,5
exec sp_InsertarVentaDetalle 3,1,5,10
exec sp_InsertarVentaDetalle 2,2,20,15 
exec sp_InsertarVentaDetalle 4,3,30,20
go












