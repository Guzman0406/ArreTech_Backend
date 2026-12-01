from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ItemVenta(BaseModel):
    producto_uuid: str
    cantidad: int = Field(gt=0)


class VentaCreate(BaseModel):
    cliente_uuid: str | None = None
    items: list[ItemVenta]


class DetalleVentaResponse(BaseModel):
    uuid: str
    producto_uuid: str
    producto_nombre: str
    cantidad: int
    precio_unitario: Decimal


class VentaResponse(BaseModel):
    uuid: str
    fecha_creacion: datetime
    cliente_uuid: str | None
    cliente_nombre: str | None
    usuario_uuid: str
    usuario_nombre: str
    total: Decimal
    detalle: list[DetalleVentaResponse] = []