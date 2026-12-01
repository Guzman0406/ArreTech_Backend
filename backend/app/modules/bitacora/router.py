from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import requiere_rol
from app.core.responses import success_response
from app.modules.bitacora.service import listar

router = APIRouter(
    prefix="/api/v1/bitacora",
    tags=["Bitacora"],
    dependencies=[Depends(requiere_rol("Administrador"))],
)


@router.get("")
async def listar_bitacora_endpoint(
    entidad: str | None = None,
    usuario_uuid: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    resultado = await listar(db, entidad=entidad, usuario_uuid=usuario_uuid)
    return success_response(data=[item.model_dump() for item in resultado])