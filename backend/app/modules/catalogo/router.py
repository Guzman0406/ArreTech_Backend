from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import requiere_rol
from app.core.responses import success_response
from app.modules.catalogo.service import listar_catalogo

router = APIRouter(
    prefix="/api/v1/catalogo",
    tags=["Catalogo"],
    dependencies=[Depends(requiere_rol("Administrador", "Ventas/Caja"))],
)


@router.get("")
async def listar_catalogo_endpoint(db: AsyncSession = Depends(get_db)):
    resultado = await listar_catalogo(db)
    return success_response(data=[item.model_dump() for item in resultado])