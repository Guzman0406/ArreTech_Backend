from app.modules.bitacora.repository import listar_bitacora
from app.modules.clientes.repository import crear_cliente
from app.modules.productos.repository import crear_producto, obtener_producto_por_id
from app.modules.roles.repository import crear_rol, obtener_rol_por_nombre
from app.modules.tickets.models import EstadoTicket
from app.modules.tickets.schemas import DetalleAgregar, TicketActualizar, TicketCreate
from app.modules.tickets.service import actualizar, agregar_pieza, crear, quitar_pieza
from app.modules.usuarios.repository import crear_usuario


async def _crear_actor(db, nombre_rol):
    rol = await obtener_rol_por_nombre(db, nombre_rol)
    if rol is None:
        rol = await crear_rol(db, nombre_rol, "rol de prueba")

    actor = crear_usuario(
        db,
        id_rol=rol.id,
        numero_empleado=None,
        nombre=nombre_rol,
        apellido="Actor",
        correo=f"actor.{nombre_rol.lower().replace('/', '-')}@arretech.com",
        contrasena_hash="x",
        telefono=None,
    )
    await db.commit()
    await db.refresh(actor)
    return actor


async def test_flujo_completo_de_ticket_con_pieza(db):
    caja = await _crear_actor(db, "Ventas/Caja")
    tecnico = await _crear_actor(db, "Técnicos")
    cliente = await crear_cliente(db, nombre="Cliente Ticket", telefono="5559998888", correo=None)

    producto = crear_producto(
        db,
        nombre="TEST Pantalla Laptop",
        descripcion=None,
        categoria=None,
        precio=1200,
        stock_actual=3,
        stock_minimo=1,
    )
    await db.commit()
    await db.refresh(producto)

    datos_ticket = TicketCreate(
        cliente_uuid=str(cliente.uuid),
        tipo_equipo="Laptop",
        equipo_modelo="HP Pavilion",
        numero_serie=None,
        especificaciones=None,
        descripcion_problema="Pantalla rota",
        fecha_entrega=None,
    )
    ticket = await crear(db, caja, datos_ticket)
    assert ticket.estado == EstadoTicket.recibido
    assert ticket.usuario_apertura_uuid == str(caja.uuid)
    assert ticket.tecnico_uuid is None

    entradas = await listar_bitacora(db, entidad="ticket")
    assert any(e.entidad_uuid == ticket.uuid and e.accion == "crear" for e in entradas)

    ticket_asignado = await actualizar(
        db, caja, "Ventas/Caja", ticket.uuid, TicketActualizar(tecnico_uuid=str(tecnico.uuid))
    )
    assert ticket_asignado.tecnico_uuid == str(tecnico.uuid)

    ticket_con_pieza = await agregar_pieza(
        db,
        ticket.uuid,
        tecnico,
        "Técnicos",
        DetalleAgregar(producto_uuid=str(producto.uuid), cantidad=2),
    )
    assert len(ticket_con_pieza.detalle) == 1
    assert ticket_con_pieza.costo_total == 2400

    producto_actualizado = await obtener_producto_por_id(db, producto.id)
    assert producto_actualizado.stock_actual == 1

    entradas = await listar_bitacora(db, entidad="ticket")
    assert any(e.accion == "agregar_pieza" and e.entidad_uuid == ticket.uuid for e in entradas)

    detalle_uuid = ticket_con_pieza.detalle[0].uuid
    ticket_sin_pieza = await quitar_pieza(db, ticket.uuid, tecnico, "Técnicos", detalle_uuid)
    assert len(ticket_sin_pieza.detalle) == 0
    assert ticket_sin_pieza.costo_total == 0

    producto_restaurado = await obtener_producto_por_id(db, producto.id)
    assert producto_restaurado.stock_actual == 3

    entradas = await listar_bitacora(db, entidad="ticket")
    assert any(e.accion == "quitar_pieza" and e.entidad_uuid == ticket.uuid for e in entradas)

    actualizado = await actualizar(
        db, caja, "Ventas/Caja", ticket.uuid, TicketActualizar(estado=EstadoTicket.en_diagnostico)
    )
    assert actualizado.estado == EstadoTicket.en_diagnostico

    entradas = await listar_bitacora(db, entidad="ticket")
    assert any(e.accion == "actualizar" and e.entidad_uuid == ticket.uuid for e in entradas)