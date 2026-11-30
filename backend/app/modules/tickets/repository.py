from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tickets.detalle_models import DetalleTicket
from app.modules.tickets.models import EstadoTicket, TicketServicio

async def obtener_ticket_por_uuid(db: AsyncSession, ticket_uuid: str) -> TicketServicio | None:
    stmt = select(TicketServicio).where(TicketServicio.uuid == ticket_uuid, TicketServicio.deleted_at.is_(None))
    resultado = await db.execute(stmt)
    return resultado.scalar_one_or_none()


async def listar_tickets(
    db: AsyncSession,
    *, 
    estado: EstadoTicket | None = None,
    id_cliente: int | None = None,
    id_usuario: int | None = None,
) -> list[TicketServicio]:
    stmt = select(TicketServicio).where(TicketServicio.deleted_at.is_(None))

    if estado is not None:
        stmt = stmt.where(TicketServicio.estado == estado)

    if id_cliente is not None:
        stmt = stmt.where(TicketServicio.id_cliente == id_cliente)

    if id_usuario is not None:
        stmt = stmt.where(TicketServicio.id_usuario == id_usuario)

    stmt = stmt.order_by(TicketServicio.created_at.desc())

    resultado = await db.execute(stmt)

    return list(resultado.scalars().all())


async def crear_ticket(
    db: AsyncSession,
    *,
    id_cliente: int,
    id_usuario: int,
    tipo_equipo: str,
    equipo_modelo: str,
    numero_serie: str | None,
    especificaciones: str | None,
    descripcion_problema: str,
    fecha_entrega: datetime | None,
) -> TicketServicio:
    ticket = TicketServicio(
        id_cliente=id_cliente,
        id_usuario=id_usuario,
        tipo_equipo=tipo_equipo,
        equipo_modelo=equipo_modelo,
        numero_serie=numero_serie,
        especificaciones=especificaciones,
        descripcion_problema=descripcion_problema,
        fecha_entrega=fecha_entrega,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return ticket


async def actualizar_ticket(db: AsyncSession, ticket: TicketServicio, cambios: dict) -> TicketServicio:
    for campo, valor in cambios.items():
        setattr(ticket, campo, valor)
    
    await db.commit()
    await db.refresh()
    return ticket


async def aplicar_cambios_ticket_sin_commit(db: AsyncSession, ticket: TicketServicio, cambios: dict) -> None:
    for campo, valor in cambio.items():
        setattr(ticket, campo, valor)


async def listar_detalle_por_ticket(db: AsyncSession, id_ticket: int) -> list[DetalleTicket]:
    stmt = select(DetalleTicket).where(
        DetalleTicket.id_ticket == id_ticket,
        DetalleTicket.deleted_at.is_(None),
    )
    resultado = await db.execute(stmt)
    return list(resultado.scalars().all())


async def obtener_detalle_por_uuid(db: AsyncSession, detalle_uuid: str) -> DetalleTicket | None:
    stmt = select(DetalleTicket).where(DetalleTicket.uuid == detalle_uuid, DetalleTicket.deleted_at.is_(None))
    resultado = await db.execute(stmt)
    return resultado.scalar_one_or_none()


async def agregar_detalle(
    db: AsyncSession,
    *,
    id_ticket: int,
    id_producto: int,
    cantidad: int,
    precio_unitario: Decimal,
) -> DetalleTicket:
    detalle = DetalleTicket(
        id_ticket=id_ticket,
        id_producto=id_producto,
        cantidad=cantidad,
        precio_unitario=precio_unitario
    )

    db.add(detalle)
    return detalle


def marcar_detalle_eliminado(detalle: DetalleTicket) -> None:
    detalle.deleted_at = datetime.now(timezone.utc)