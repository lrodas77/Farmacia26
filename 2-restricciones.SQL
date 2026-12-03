USE FARMACIA26
GO

---------FOREIGN KEY --------------------
ALTER TABLE PRODUCTO
ADD CONSTRAINT FK_PROD_IDLINEA
FOREIGN KEY (IDLINEA)
REFERENCES LINEA(IDLINEA)
ON UPDATE CASCADE 
GO

alter table venta
add constraint FK_VENTA_IDUSU
foreign key (idusu)      
references usuario(idusu)
ON UPDATE CASCADE

alter table compra
add constraint FK_COMPRA_IDUSU
foreign key (idusu)
references usuario(idusu)
ON UPDATE CASCADE


ALTER TABLE VENTADETALLE
ADD CONSTRAINT FK_VENDET_IDPROD
FOREIGN KEY (IDPRODUCTO)
REFERENCES PRODUCTO(IDPRODUCTO)
ON UPDATE CASCADE 
GO

ALTER TABLE VENTADETALLE
ADD CONSTRAINT FK_VENDET_IDVENTA
FOREIGN KEY (IDVENTA)
REFERENCES VENTA(IDVENTA)
ON UPDATE CASCADE
GO

ALTER TABLE COMPRADETALLE
ADD CONSTRAINT FK_COMPDET_IDPROD
FOREIGN KEY (idproducto)
REFERENCES PRODUCTO(idproducto)
ON UPDATE CASCADE 
GO

ALTER TABLE COMPRADETALLE
ADD CONSTRAINT FK_COMPDET_IDCOMPRA
FOREIGN KEY (idcompra)
REFERENCES COMPRA(idcompra)
ON UPDATE CASCADE
GO

ALTER TABLE LOTE
ADD CONSTRAINT FK_LOTE_IDPROD
FOREIGN KEY (idproducto)
REFERENCES PRODUCTO(idproducto)
ON UPDATE CASCADE
GO

ALTER TABLE LOTE
ADD CONSTRAINT FK_LOTE_IDCOMPRA         
FOREIGN KEY (idcompra)
REFERENCES COMPRA(idcompra)
ON UPDATE CASCADE
GO

-------------CHECK -------------------
ALTER TABLE VENTA
ADD CONSTRAINT CH_VENTA_ESTADO
CHECK (ESTADO IN ('R','A','X'))
GO

ALTER TABLE COMPRA
ADD CONSTRAINT CH_COMPRA_ESTADO
CHECK (ESTADO IN ('R','A','X'))
GO

alter table producto
add constraint CH_PROD_STOCK
check (STOCK>=0)
go  

alter table producto
add constraint CH_PROD_PRECIOU  
check (PRECIOU>=0)
go

alter table lote
add constraint CH_LOTE_STOCK
check (STOCK>=0)
go

alter table lote
add constraint CH_LOTE_CANTIDADC
check (CANTIDADC>=0)
go

alter table lote
add constraint CH_LOTE_COSTOU
check (COSTOU>=0)
go

alter table ventadetalle
add constraint CH_VENDET_CANTIDAD
check (CANTIDAD>=0)
go

alter table ventadetalle
add constraint CH_VENDET_PRECIOU
check (PRECIOU>=0)
go

alter table compradetalle
add constraint CH_COMPDET_CANTIDAD
check (CANTIDAD>=0)
go

alter table compradetalle
add constraint CH_COMPDET_PRECIOU
check (PRECIOU>=0)
go


alter table usuario
add constraint CH_USU_ESTADO
check (ESTADO IN ('A','X')) 
go
-------------------DEFAULT------------------
ALTER TABLE PRODUCTO  
ADD CONSTRAINT DF_PROD_STOCK
DEFAULT 0
FOR STOCK 
go

ALTER TABLE PRODUCTO  
ADD CONSTRAINT DF_PROD_PRECIOU
DEFAULT 0
FOR PRECIOU 
go

Alter table venta 
add constraint DF_VENTA_TOTAL
default 0
for importe
go

Alter table venta
add constraint DF_VENTA_FECHA
default getdate()   
for fechav  
go

alter table venta
add constraint DF_VENTA_ESTADO
default 'R'
for estado
go

alter table compra
add constraint DF_COMPRA_TOTAL  
default 0
for importe
go

alter table compra
add constraint DF_COMPRA_FECHA
default getdate()
for fechac
go

alter table compra
add constraint DF_COMPRA_ESTADO
default 'R'
for estado
go  

alter table lote
add constraint DF_LOTE_STOCK
default 0
for stock
go

