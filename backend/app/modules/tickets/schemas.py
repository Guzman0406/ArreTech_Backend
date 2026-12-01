from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.modules.tickets.models import EstadoTicket


class TicketCreate(BaseModel):
    cliente_uuid: str
    tipo_equipo: str
    equipo_modelo: str
    numero_serie: str | None = None
    especificaciones: str | None = None
    descripcion_problema: str
    fecha_entrega: datetime | None = None


class TicketActualizar(BaseModel):
    estado: EstadoTicket | None = None
    tecnico_uuid: str | None = None
    descripcion_problema: str | None = None
    fecha_entrega: datetime | None = None
    costo_mano_obra: Decimal | None = None
    evidencias: str | None = None


class DetalleTicketResponse(BaseModel):
    uuid: str
    producto_uuid: str
    producto_nombre: str
    cantidad: int
    precio_unitario: Decimal


class TicketResponse(BaseModel):
    uuid: str
    fecha_creacion: datetime
    cliente_uuid: str
    cliente_nombre: str
    tipo_equipo: str
    equipo_modelo: str
    numero_serie: str | None
    especificaciones: str | None
    usuario_apertura_uuid: str
    usuario_apertura_nombre: str
    tecnico_uuid: str | None
    tecnico_nombre: str | None
    descripcion_problema: str
    estado: EstadoTicket
    fecha_entrega: datetime | None
    costo_mano_obra: Decimal
    costo_total: Decimal | None
    evidencias: str | None
    detalle: list[DetalleTicketResponse] = []


class DetalleAgregar(BaseModel):
    producto_uuid: str
    cantidad: int = Field(gt=0)