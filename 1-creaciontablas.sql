USE MASTER
GO
CREATE DATABASE FARMACIA26
GO

USE FARMACIA26
GO


CREATE TABLE linea
( idlinea int identity(1,1) primary key,
  nombre varchar(20) not null
)
go


create table venta
( idventa int identity(1,1) primary key,
  fechav date not null,
  importe smallmoney not null,
  estado char(1),
  idusu varchar(10) not null
)

go
create table compra
( idcompra int identity(1,1) primary key,
  fechac date,
  importe smallmoney,
  estado char(1),
  idusu varchar(10) not null  
  )
go

create table producto
( idproducto int identity(1,1) primary key,
  codigo varchar(10) not null,
  nombre varchar(50) not null,
  stock smallint not null,
  precioU smallmoney not null,
  composicion varchar(100),     
  idlinea int)
go
create table ventadetalle
( idproducto int,
  idventa int,
  cantidad smallint,
  preciou smallmoney,
  subimporte as (cantidad*precioU)
  Primary key (idproducto,idventa)
)
go
create table compradetalle
( idproducto int,
  idcompra int,
  cantidad smallint,
  fechav date,
  preciou smallmoney,
  subimporte as (cantidad*precioU)
  primary key (idproducto,idcompra)
)	
go
create table lote
( idlote int identity(1,1) primary key,
  idcompra int,
  idproducto int,
  fechac date,
  fechav date,
  cantidadc smallint,
  stock smallint,
  costou smallmoney,
  )
go


create table usuario
  ( idusu varchar(10) primary key,
    nombre varchar(50) not null,
    clave varchar(10),
    estado char(1) not null
  ) 
go

