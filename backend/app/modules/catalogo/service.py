from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.clientes.repository import obtener_cliente_por_id
from app.modules.catalogo.schemas import ItemCatalogoResponse
from app.modules.tickets.repository import listar_tickets
from app.modules.usuarios.repository import obtener_usuario_por_id
from app.modules.ventas.repository import listar_ventas


async def listar_catalogo(db: AsyncSession) -> list[ItemCatalogoResponse]:
    tickets = await listar_tickets(db)
    ventas = await listar_ventas(db)

    resultado = []

    for ticket in tickets:
        cliente = await obtener_cliente_por_id(db, ticket.id_cliente)
        usuario = await obtener_usuario_por_id(db, ticket.id_usuario_apertura)
        
        resultado.append(
            ItemCatalogoResponse(
                tipo="ticket",
                uuid=str(ticket.uuid),
                fecha=ticket.created_at,
                cliente_uuid=str(cliente.uuid),
                cliente_nombre=cliente.nombre,
                usuario_uuid=str(usuario.uuid),
                usuario_nombre=f"{usuario.nombre} {usuario.apellido}",
                monto=ticket.costo_total,
                estado=ticket.estado.value,
            )
        )

    for venta in ventas:
        cliente_uuid = None
        cliente_nombre = None
        if venta.id_cliente is not None:
            cliente = await obtener_cliente_por_id(db, venta.id_cliente)
            cliente_uuid = str(cliente.uuid)
            cliente_nombre = cliente.nombre

        usuario = await obtener_usuario_por_id(db, venta.id_usuario)

        resultado.append(
            ItemCatalogoResponse(
                tipo="venta",
                uuid=str(venta.uuid),
                fecha=venta.created_at,
                cliente_uuid=cliente_uuid,
                cliente_nombre=cliente_nombre,
                usuario_uuid=str(usuario.uuid),
                usuario_nombre=f"{usuario.nombre} {usuario.apellido}",
                monto=venta.total,
                estado=None,
            )
        )

    resultado.sort(key=lambda item: item.fecha, reverse=True)

    return resultado