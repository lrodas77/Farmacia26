Use FARMACIA26
go
------------ IMPORTE TOTAL VENTA ---------------
create procedure sp_ImporteVenta @id int AS
   -- ISNULL evita dejar importe en NULL cuando se borra la última línea.
   update venta set 
   importe=ISNULL((select sum(subimporte) from ventadetalle
   where idventa = @id),0)
   where idventa=@id  
GO

create trigger dis_ImporteTotalVenta ON ventadetalle after insert,update AS
declare @id int
      select @id=idventa from inserted 
      exec sp_ImporteVenta @id
go

create trigger dis_ImporteTotalVenta1 ON ventadetalle after delete AS
declare @id int
      select @id=idventa from deleted 
      exec sp_ImporteVenta @id
go

----------- IMPORTE TOTAL COMPRA ----------------
create procedure sp_ImporteCompra @id int AS
  -- ISNULL evita dejar importe en NULL cuando se borra la última línea.
  update compra set importe=ISNULL((select sum(subimporte) from compradetalle
   where idcompra = @id),0)
   where idcompra=@id  
GO

create trigger dis_ImporteTotalCompra ON compradetalle after insert,update AS
declare @id int
      select @id=idcompra from inserted 
      exec sp_ImporteCompra @id
go

create trigger dis_ImporteTotalCompra1 ON compradetalle after delete AS
declare @id int
      select @id=idcompra from deleted 
      exec sp_ImporteCompra @id
go

-----------  PRECIO UNITARIO DE VENTA ----------------

Create procedure sp_PrecioUnitario @codigo int AS
  Declare @precio smallmoney
      select @precio=avg(costou) from lote WHERE
      idproducto=@codigo and stock>=1

      -- Si no queda stock se conserva el precio vigente: volver a aplicar
      -- el margen en cada recálculo lo multiplicaría indefinidamente.
      if @precio is not null
         set @precio=@precio * 1.25
      else
         select @precio=precioU from producto where idproducto=@codigo

      update producto set precioU = ISNULL(@precio,0) where idproducto=@codigo
go   

create trigger dis_PrecioVenta ON lote after insert,update,delete AS
   declare @idpro int 
   declare cur cursor local fast_forward for
       select idproducto from (select idproducto from inserted
                               union select idproducto from deleted) x
   open cur
   fetch cur into @idpro
   while @@fetch_status=0
   begin
       exec sp_PrecioUnitario @idpro
       fetch cur into @idpro
   end
   close cur
   deallocate cur
go   

------------------ ACTUALIZAR STOCK PRODUCTO ----------

create procedure sp_ActualizarStockProducto @idpro int AS
  Declare @stock smallint
      -- ISNULL evita grabar NULL cuando todos los lotes quedan agotados.
      select @stock=ISNULL(sum(stock),0) from lote WHERE idproducto=@idpro and stock>=1
      update producto set stock = @stock where idproducto=@idpro
go

create trigger dis_ActualizarStockProducto ON lote after insert,update,delete AS
   declare @idpro int 
   declare cur cursor local fast_forward for
       select idproducto from (select idproducto from inserted
                               union select idproducto from deleted) x
   open cur
   fetch cur into @idpro
   while @@fetch_status=0
   begin
       exec sp_ActualizarStockProducto @idpro
       fetch cur into @idpro
   end
   close cur
   deallocate cur
go
---------------- GENERAR LOTES ---------------
create procedure sp_generarlotes @nro int as 
    declare @fechac date
    declare curdet cursor for 
      select idcompra,idproducto,cantidad,fechav,preciou 
      from compradetalle where idcompra=@nro
    
    declare @idcom int
    declare @idpro int
    declare @cant int 
    declare @fechav date
    declare @costou smallmoney
    
    declare @cursorabierto bit =0;

   begin try 
   begin tran   

    select @fechac = fechac from compra where idcompra=@nro
    open curdet;
    set @cursorabierto=1;
    
    fetch curdet into @idcom,@idpro,@cant,@fechav,@costou 
    while (@@fetch_status=0) 
     begin
        insert into lote (idcompra,idproducto,fechac,cantidadc,fechav,stock,costou) 
        values (@idcom,@idpro,@fechac,@cant,@fechav,@cant,@costou)
        fetch curdet into @idcom,@idpro,@cant,@fechav,@costou 
     end
     commit tran; 
   close curdet;
   set @cursorabierto=0;
  deallocate curdet;
end try 
   begin catch  
        rollback tran;
        if @cursorabierto=1
         close curdet; 
        deallocate curdet; 
        THROW;
  end catch 
go

create trigger dis_generarlotes ON compra after update AS
   declare @estadoA char(1) 
   declare @estadoN char(1)
   declare @idcom int   
       select @estadoA=estado from deleted  
       select @estadoN=estado from inserted  
       if @estadoN='A' and @estadoA='R'
       begin
        select @idcom=idcompra from inserted 
        exec sp_generarlotes @idcom
       end
 go

--------------- DISMINUIR STOCK DE LOTES ----------------
 create procedure sp_DisminuirStockLote @idpro int,@cant smallint AS
  Declare @stock smallint
  declare @idlote int
  declare cursorlote cursor for
    select idlote,stock from lote where idproducto=@idpro and stock>=1
    order by fechac asc 
  declare @cursorabierto bit =0;     
  declare @dis int
  begin try 
   begin tran   
    select @dis=stock from producto where idproducto=@idpro
    if @dis >= @cant 
    begin
    open cursorlote;
    set @cursorabierto=1
    fetch cursorlote into @idlote,@stock 
    while (@@fetch_status=0) 
     begin
        
        if @cant<=@stock 
          begin
           update lote set stock=stock-@cant where idlote=@idlote
           break;
          end
        else
          begin  
            update lote set stock=0 where idlote=@idlote
            set @cant=@cant-@stock
            fetch cursorlote into @idlote,@stock 
          end     
     end
   commit tran; 
   close cursorlote;
   set @cursorabierto=0
  deallocate cursorlote; 
  end
  else
       THROW 50001, 'Error: No hay suficiente stock disponible para este producto.', 1;
end try 
   begin catch  
        ROLLBACK TRAN 
        IF @cursorabierto =1
             CLOSE cursorlote;
        DEALLOCATE cursorlote;
        THROW;
   end catch 
go

create trigger dis_DisminuirStockLote ON venta after update  AS
   declare @estadoA char(1) 
   declare @estadoN char(1)
   
   declare @idpro int 
   declare @cant smallint
   declare cursorven cursor for
    select idproducto,cantidad from ventadetalle 
    where idventa= (select idventa from inserted)
  
   declare @cursorabierto bit =0;  
  
  begin TRY
  begin tran 
       select @estadoA=estado from deleted  
       select @estadoN=estado from inserted  
       
       open cursorven;
       set @cursorabierto=1
       if @estadoN='A' and @estadoA='R'
       begin
        fetch cursorven into @idpro,@cant 
        while (@@fetch_status=0) 
          begin
            exec sp_DisminuirStockLote @idpro,@cant
            fetch cursorven into @idpro,@cant 
          end 
       end
   commit tran;
   close cursorven;
   SET @cursorabierto=0
  deallocate cursorven;
end try 
   begin catch  
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        IF @cursorabierto = 1
              CLOSE cursorven;
        DEALLOCATE cursorven;
        THROW;
   end catch 
go
