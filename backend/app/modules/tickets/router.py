from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import requiere_rol
from app.core.responses import success_response
from app.modules.tickets.models import EstadoTicket
from app.modules.tickets.schemas import DetalleAgregar, TicketActualizar, TicketCreate
from app.modules.tickets.service import actualizar, agregar_pieza, crear, listar, obtener, quitar_pieza

router = APIRouter(prefix="/api/v1/tickets", tags=["Tickets"])


@router.get("")
async def listar_tickets_endpoint(
    estado: EstadoTicket | None = None,
    cliente_uuid: str | None = None,
    tecnico_uuid: str | None = None,
    usuario_actual=Depends(requiere_rol("Administrador", "Ventas/Caja", "Técnicos")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await listar(db, estado=estado, cliente_uuid=cliente_uuid, tecnico_uuid=tecnico_uuid)
    return success_response(data=[t.model_dump() for t in resultado])


@router.get("/{ticket_uuid}")
async def obtener_ticket_endpoint(
    ticket_uuid: UUID,
    usuario_actual=Depends(requiere_rol("Administrador", "Ventas/Caja", "Técnicos")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await obtener(db, str(ticket_uuid))
    return success_response(data=resultado.model_dump())


@router.post("")
async def crear_ticket_endpoint(
    datos: TicketCreate,
    usuario_actual=Depends(requiere_rol("Administrador", "Ventas/Caja")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await crear(db, usuario_actual.usuario, datos)
    return success_response(data=resultado.model_dump())


@router.patch("/{ticket_uuid}")
async def actualizar_ticket_endpoint(
    ticket_uuid: UUID,
    datos: TicketActualizar,
    usuario_actual=Depends(requiere_rol("Administrador", "Ventas/Caja", "Técnicos")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await actualizar(db, usuario_actual.usuario, usuario_actual.rol, str(ticket_uuid), datos)
    return success_response(data=resultado.model_dump())


@router.post("/{ticket_uuid}/piezas")
async def agregar_pieza_endpoint(
    ticket_uuid: UUID,
    datos: DetalleAgregar,
    usuario_actual=Depends(requiere_rol("Administrador", "Técnicos")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await agregar_pieza(db, str(ticket_uuid), usuario_actual.usuario, usuario_actual.rol, datos)
    return success_response(data=resultado.model_dump())


@router.delete("/{ticket_uuid}/piezas/{detalle_uuid}")
async def quitar_pieza_endpoint(
    ticket_uuid: UUID,
    detalle_uuid: UUID,
    usuario_actual=Depends(requiere_rol("Administrador", "Técnicos")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await quitar_pieza(db, str(ticket_uuid), usuario_actual.usuario, usuario_actual.rol, str(detalle_uuid))
    return success_response(data=resultado.model_dump())