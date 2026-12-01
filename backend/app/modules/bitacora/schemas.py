from datetime import datetime

from pydantic import BaseModel


class BitacoraResponse(BaseModel):
    uuid: str
    usuario_uuid: str
    usuario_nombre: str
    accion: str
    entidad: str
    entidad_uuid: str
    detalle: str | None
    fecha: datetime