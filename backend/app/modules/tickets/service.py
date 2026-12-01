from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.modules.bitacora.repository import registrar_bitacora_sin_commit
from app.modules.clientes.repository import obtener_cliente_por_id, obtener_cliente_por_uuid
from app.modules.movimientos.models import TipoMovimiento
from app.modules.movimientos.repository import agregar_movimiento
from app.modules.productos.repository import obtener_producto_por_id, obtener_producto_por_uuid
from app.modules.roles.repository import obtener_rol_por_id
from app.modules.tickets.detalle_models import DetalleTicket
from app.modules.tickets.models import EstadoTicket, TicketServicio
from app.modules.tickets.repository import (
    agregar_detalle,
    aplicar_cambios_ticket_sin_commit,
    actualizar_ticket,
    crear_ticket,
    listar_detalle_por_ticket,
    listar_tickets,
    marcar_detalle_eliminado,
    obtener_detalle_por_uuid,
    obtener_ticket_por_uuid,
)
from app.modules.tickets.schemas import (
    DetalleAgregar,
    DetalleTicketResponse,
    TicketActualizar,
    TicketCreate,
    TicketResponse,
)
from app.modules.usuarios.models import EstadoUsuario, Usuario
from app.modules.usuarios.repository import obtener_usuario_por_id, obtener_usuario_por_uuid

ESTADOS_CERRADOS = (EstadoTicket.cancelado, EstadoTicket.entregado)

ROL_ADMINISTRADOR = "Administrador"
ROL_TECNICOS = "Técnicos"

ESTADO_TRANSICIONES = {
    EstadoTicket.recibido: {EstadoTicket.en_diagnostico, EstadoTicket.cancelado},
    EstadoTicket.en_diagnostico: {EstadoTicket.en_reparacion, EstadoTicket.esperando_pieza, EstadoTicket.cancelado},
    EstadoTicket.en_reparacion: {EstadoTicket.esperando_pieza, EstadoTicket.terminado, EstadoTicket.cancelado},
    EstadoTicket.esperando_pieza: {EstadoTicket.en_reparacion, EstadoTicket.cancelado},
    EstadoTicket.terminado: {EstadoTicket.entregado, EstadoTicket.cancelado},
    EstadoTicket.entregado: set(),
    EstadoTicket.cancelado: set(),
}

ESTADOS_SOLO_VENTAS_ADMIN = {EstadoTicket.entregado, EstadoTicket.cancelado}


async def _detalle_a_respuesta(db: AsyncSession, detalle: DetalleTicket) -> DetalleTicketResponse:
    producto = await obtener_producto_por_id(db, detalle.id_producto)
    return DetalleTicketResponse(
        uuid=str(detalle.uuid),
        producto_uuid=str(producto.uuid),
        producto_nombre=producto.nombre,
        cantidad=detalle.cantidad,
        precio_unitario=detalle.precio_unitario,
    )


async def _ticket_a_respuesta(db: AsyncSession, ticket: TicketServicio) -> TicketResponse:
    cliente = await obtener_cliente_por_id(db, ticket.id_cliente)
    usuario_apertura = await obtener_usuario_por_id(db, ticket.id_usuario_apertura)

    tecnico_uuid = None
    tecnico_nombre = None
    if ticket.id_tecnico is not None:
        tecnico = await obtener_usuario_por_id(db, ticket.id_tecnico)
        tecnico_uuid = str(tecnico.uuid)
        tecnico_nombre = f"{tecnico.nombre} {tecnico.apellido}"

    detalles = await listar_detalle_por_ticket(db, ticket.id)

    detalle_respuesta = []
    for detalle in detalles:
        detalle_respuesta.append(await _detalle_a_respuesta(db, detalle))

    return TicketResponse(
        uuid=str(ticket.uuid),
        fecha_creacion=ticket.created_at,
        cliente_uuid=str(cliente.uuid),
        cliente_nombre=cliente.nombre,
        tipo_equipo=ticket.tipo_equipo,
        equipo_modelo=ticket.equipo_modelo,
        numero_serie=ticket.numero_serie,
        especificaciones=ticket.especificaciones,
        usuario_apertura_uuid=str(usuario_apertura.uuid),
        usuario_apertura_nombre=f"{usuario_apertura.nombre} {usuario_apertura.apellido}",
        tecnico_uuid=tecnico_uuid,
        tecnico_nombre=tecnico_nombre,
        descripcion_problema=ticket.descripcion_problema,
        estado=ticket.estado,
        fecha_entrega=ticket.fecha_entrega,
        costo_mano_obra=ticket.costo_mano_obra,
        costo_total=ticket.costo_total,
        evidencias=ticket.evidencias,
        detalle=detalle_respuesta,
    )


async def _recalcular_costo_total_sin_commit(db: AsyncSession, ticket: TicketServicio) -> None:
    detalles = await listar_detalle_por_ticket(db, ticket.id)
    suma_piezas = sum((d.cantidad * d.precio_unitario for d in detalles), Decimal("0"))
    aplicar_cambios_ticket_sin_commit(ticket, {"costo_total": suma_piezas + ticket.costo_mano_obra})


async def _devolver_piezas_sin_commit(db: AsyncSession, ticket: TicketServicio, usuario_actual: Usuario) -> None:
    detalles = await listar_detalle_por_ticket(db, ticket.id)
    for detalle in detalles:
        producto = await obtener_producto_por_id(db, detalle.id_producto)
        producto.stock_actual += detalle.cantidad

        agregar_movimiento(
            db,
            id_producto=producto.id,
            id_usuario=usuario_actual.id,
            tipo_movimiento=TipoMovimiento.entrada,
            cantidad=detalle.cantidad,
            referencia=f"Ticket cancelado {ticket.uuid}",
        )

        marcar_detalle_eliminado(detalle)


async def listar(
    db: AsyncSession,
    *,
    estado: EstadoTicket | None = None,
    cliente_uuid: str | None = None,
    tecnico_uuid: str | None = None,
) -> list[TicketResponse]:
    id_cliente = None

    if cliente_uuid is not None:
        cliente = await obtener_cliente_por_uuid(db, cliente_uuid)
        if cliente is None:
            raise NotFoundError("Cliente no encontrado")
        id_cliente = cliente.id

    id_tecnico = None
    if tecnico_uuid is not None:
        tecnico = await obtener_usuario_por_uuid(db, tecnico_uuid)
        if tecnico is None:
            raise NotFoundError("Usuario no encontrado")
        id_tecnico = tecnico.id

    tickets = await listar_tickets(db, estado=estado, id_cliente=id_cliente, id_tecnico=id_tecnico)

    resultado = []
    for ticket in tickets:
        resultado.append(await _ticket_a_respuesta(db, ticket))
    return resultado


async def obtener(db: AsyncSession, ticket_uuid: str) -> TicketResponse:
    ticket = await obtener_ticket_por_uuid(db, ticket_uuid)
    if ticket is None:
        raise NotFoundError("Ticket no encontrado")
    return await _ticket_a_respuesta(db, ticket)


async def crear(db: AsyncSession, usuario_actual: Usuario, datos: TicketCreate) -> TicketResponse:
    cliente = await obtener_cliente_por_uuid(db, datos.cliente_uuid)
    if cliente is None:
        raise NotFoundError("Cliente no encontrado")

    ticket = crear_ticket(
        db,
        id_cliente=cliente.id,
        id_usuario_apertura=usuario_actual.id,
        tipo_equipo=datos.tipo_equipo,
        equipo_modelo=datos.equipo_modelo,
        numero_serie=datos.numero_serie,
        especificaciones=datos.especificaciones,
        descripcion_problema=datos.descripcion_problema,
        fecha_entrega=datos.fecha_entrega,
    )

    await db.flush()

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="crear",
        entidad="ticket",
        entidad_uuid=str(ticket.uuid),
        detalle=f"Ticket abierto para {cliente.nombre}: {datos.tipo_equipo} {datos.equipo_modelo}",
    )

    await db.commit()
    await db.refresh(ticket)

    return await _ticket_a_respuesta(db, ticket)


async def actualizar(
    db: AsyncSession, usuario_actual: Usuario, rol_actual: str, ticket_uuid: str, datos: TicketActualizar
) -> TicketResponse:
    ticket = await obtener_ticket_por_uuid(db, ticket_uuid)
    if ticket is None:
        raise NotFoundError("Ticket no encontrado")

    if ticket.estado in ESTADOS_CERRADOS:
        raise ConflictError("Este ticket ya está cerrado (entregado o cancelado) y no se puede modificar")

    cambios = {}

    if datos.tecnico_uuid is not None:
        if rol_actual == ROL_TECNICOS:
            raise ForbiddenError("Un técnico no puede asignar o reasignar el técnico de un ticket")

        tecnico = await obtener_usuario_por_uuid(db, datos.tecnico_uuid)
        if tecnico is None:
            raise NotFoundError("Usuario no encontrado")

        rol_tecnico = await obtener_rol_por_id(db, tecnico.id_rol)
        if rol_tecnico.nombre != ROL_TECNICOS or tecnico.estado != EstadoUsuario.activo:
            raise BadRequestError("El usuario indicado no es un técnico activo")

        cambios["id_tecnico"] = tecnico.id

    if datos.estado is not None:
        permitidos = ESTADO_TRANSICIONES.get(ticket.estado, set())
        if datos.estado not in permitidos:
            raise ConflictError(f"No se puede pasar de '{ticket.estado.value}' a '{datos.estado.value}'")

        if datos.estado in ESTADOS_SOLO_VENTAS_ADMIN and rol_actual == ROL_TECNICOS:
            raise ForbiddenError("Un técnico no puede marcar un ticket como entregado o cancelado")

        cambios["estado"] = datos.estado

    if datos.descripcion_problema is not None:
        cambios["descripcion_problema"] = datos.descripcion_problema

    if datos.fecha_entrega is not None:
        cambios["fecha_entrega"] = datos.fecha_entrega

    if datos.evidencias is not None:
        cambios["evidencias"] = datos.evidencias

    if datos.costo_mano_obra is not None:
        cambios["costo_mano_obra"] = datos.costo_mano_obra

    aplicar_cambios_ticket_sin_commit(ticket, cambios)

    if datos.estado == EstadoTicket.cancelado:
        await _devolver_piezas_sin_commit(db, ticket, usuario_actual)

    if datos.costo_mano_obra is not None or datos.estado == EstadoTicket.cancelado:
        await _recalcular_costo_total_sin_commit(db, ticket)

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="actualizar",
        entidad="ticket",
        entidad_uuid=str(ticket.uuid),
        detalle=f"Campos actualizados: {', '.join(cambios.keys())}",
    )

    await db.commit()
    await db.refresh(ticket)

    return await _ticket_a_respuesta(db, ticket)


async def agregar_pieza(
    db: AsyncSession, ticket_uuid: str, usuario_actual: Usuario, rol_actual: str, datos: DetalleAgregar
) -> TicketResponse:
    ticket = await obtener_ticket_por_uuid(db, ticket_uuid)
    if ticket is None:
        raise NotFoundError("Ticket no encontrado")

    if ticket.estado in ESTADOS_CERRADOS:
        raise ConflictError("No se pueden agregar piezas a un ticket cancelado o entregado")

    if rol_actual != ROL_ADMINISTRADOR and ticket.id_tecnico != usuario_actual.id:
        raise ForbiddenError("Solo el técnico asignado a este ticket puede agregarle piezas")

    producto = await obtener_producto_por_uuid(db, datos.producto_uuid)
    if producto is None:
        raise NotFoundError("Producto no encontrado")

    if producto.stock_actual < datos.cantidad:
        raise ConflictError("No hay stock suficiente para agregar esta pieza")

    producto.stock_actual -= datos.cantidad

    agregar_detalle(
        db,
        id_ticket=ticket.id,
        id_producto=producto.id,
        cantidad=datos.cantidad,
        precio_unitario=producto.precio,
    )
    agregar_movimiento(
        db,
        id_producto=producto.id,
        id_usuario=usuario_actual.id,
        tipo_movimiento=TipoMovimiento.salida,
        cantidad=datos.cantidad,
        referencia=f"Pieza agregada al ticket {ticket.uuid}",
    )

    await _recalcular_costo_total_sin_commit(db, ticket)

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="agregar_pieza",
        entidad="ticket",
        entidad_uuid=str(ticket.uuid),
        detalle=f"{datos.cantidad} unidad(es) de {producto.nombre}",
    )

    await db.commit()
    await db.refresh(ticket)

    return await _ticket_a_respuesta(db, ticket)


async def quitar_pieza(
    db: AsyncSession, ticket_uuid: str, usuario_actual: Usuario, rol_actual: str, detalle_uuid: str
) -> TicketResponse:
    ticket = await obtener_ticket_por_uuid(db, ticket_uuid)
    if ticket is None:
        raise NotFoundError("Ticket no encontrado")

    if ticket.estado in ESTADOS_CERRADOS:
        raise ConflictError("No se pueden quitar piezas de un ticket cancelado o entregado")

    if rol_actual != ROL_ADMINISTRADOR and ticket.id_tecnico != usuario_actual.id:
        raise ForbiddenError("Solo el técnico asignado a este ticket puede quitarle piezas")

    detalle = await obtener_detalle_por_uuid(db, detalle_uuid)
    if detalle is None or detalle.id_ticket != ticket.id:
        raise NotFoundError("Detalle no encontrado en este ticket")

    producto = await obtener_producto_por_id(db, detalle.id_producto)
    producto.stock_actual += detalle.cantidad

    agregar_movimiento(
        db,
        id_producto=producto.id,
        id_usuario=usuario_actual.id,
        tipo_movimiento=TipoMovimiento.entrada,
        cantidad=detalle.cantidad,
        referencia=f"Pieza quitada del ticket {ticket.uuid}",
    )

    marcar_detalle_eliminado(detalle)

    await _recalcular_costo_total_sin_commit(db, ticket)

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="quitar_pieza",
        entidad="ticket",
        entidad_uuid=str(ticket.uuid),
        detalle=f"{detalle.cantidad} unidad(es) de producto id {producto.id}",
    )

    await db.commit()
    await db.refresh(ticket)

    return await _ticket_a_respuesta(db, ticket)