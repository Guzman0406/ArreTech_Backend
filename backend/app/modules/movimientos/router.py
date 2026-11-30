from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import requiere_rol
from app.core.responses import success_response
from app.modules.movimientos.models import TipoMovimiento
from app.modules.movimientos.schemas import MovimientoCreate
from app.modules.movimientos.service import listar, registrar

router = APIRouter(
    prefix="/api/v1/movimientos",
    tags=["Movimientos"],
    dependencies=[Depends(requiere_rol("Administrador", "Bodega"))],
)


@router.get("")
async def listar_movimientos_endpoint(
    producto_uuid: str | None = None,
    tipo_movimiento: TipoMovimiento | None = None,
    db: AsyncSession = Depends(get_db),
):
    resultado = await listar(db, producto_uuid=producto_uuid, tipo_movimiento=tipo_movimiento)
    return success_response(data=[m.model_dump() for m in resultado])


@router.post("")
async def registrar_movimiento_endpoint(
    datos: MovimientoCreate,
    usuario_actual=Depends(requiere_rol("Administrador", "Bodega")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await registrar(db, usuario_actual.usuario, datos)
    return success_response(data=resultado.model_dump())