from pydantic import BaseModel
from datetime import datetime

from app.modules.movimientos.models import TipoMovimiento


class MovimientoCreate(BaseModel):
    producto_uuid: str
    tipo_movimiento: TipoMovimiento
    cantidad: int
    referencia: str | None = None


class MovimientoResponse(BaseModel):
    uuid: str
    fecha_creacion: datetime
    producto_uuid: str
    producto_nombre: str
    usuario_uuid: str
    usuario_nombre: str
    tipo_movimiento: TipoMovimiento
    cantidad: int
    referencia: str | None