from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class ItemCatalogoResponse(BaseModel):
    tipo: str
    uuid: str
    fecha: datetime
    cliente_uuid: str | None
    cliente_nombre: str | None
    usuario_uuid: str
    usuario_nombre: str
    monto: Decimal | None
    estado: str | None