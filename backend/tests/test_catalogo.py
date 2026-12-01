from app.modules.catalogo.service import listar_catalogo
from app.modules.clientes.repository import crear_cliente
from app.modules.productos.repository import crear_producto
from app.modules.roles.repository import crear_rol, obtener_rol_por_nombre
from app.modules.tickets.repository import crear_ticket
from app.modules.usuarios.repository import crear_usuario
from app.modules.ventas.schemas import ItemVenta, VentaCreate
from app.modules.ventas.service import crear as crear_venta


async def _crear_usuario_prueba(db):
    rol = await obtener_rol_por_nombre(db, "Ventas/Caja")
    if rol is None:
        rol = await crear_rol(db, "Ventas/Caja", "rol de prueba")

    actor = crear_usuario(
        db,
        id_rol=rol.id,
        numero_empleado=None,
        nombre="Test",
        apellido="Catalogo",
        correo="test.catalogo@arretech.com",
        contrasena_hash="x",
        telefono=None,
    )
    await db.commit()
    await db.refresh(actor)
    return actor


async def test_catalogo_junta_tickets_y_ventas(db):
    usuario = await _crear_usuario_prueba(db)
    cliente = await crear_cliente(db, nombre="Cliente Catalogo", telefono="5550001111", correo=None)

    ticket = crear_ticket(
        db,
        id_cliente=cliente.id,
        id_usuario_apertura=usuario.id,        
        tipo_equipo="Laptop",
        equipo_modelo="Dell XPS",
        numero_serie=None,
        especificaciones=None,
        descripcion_problema="No enciende",
        fecha_entrega=None,
    )
    await db.commit()
    await db.refresh(ticket)

    producto = crear_producto(
        db,
        nombre="TEST Cable HDMI",
        descripcion=None,
        categoria=None,
        precio=80,
        stock_actual=10,
        stock_minimo=1,
    )
    await db.commit()
    await db.refresh(producto)

    datos_venta = VentaCreate(cliente_uuid=None, items=[ItemVenta(producto_uuid=str(producto.uuid), cantidad=1)])
    await crear_venta(db, usuario, datos_venta)

    resultado = await listar_catalogo(db)

    tipos_por_uuid = {item.uuid: item.tipo for item in resultado}
    assert tipos_por_uuid[str(ticket.uuid)] == "ticket"

    assert any(item.tipo == "venta" for item in resultado)
    assert any(item.tipo == "ticket" and item.estado == "recibido" for item in resultado)
