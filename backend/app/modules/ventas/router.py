from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import requiere_rol
from app.core.responses import success_response
from app.modules.ventas.schemas import VentaCreate
from app.modules.ventas.service import crear, listar, obtener

router = APIRouter(
    prefix="/api/v1/ventas",
    tags=["Ventas"],
    dependencies=[Depends(requiere_rol("Administrador", "Ventas/Caja"))],
)


@router.get("")
async def listar_ventas_endpoint(
    cliente_uuid: str | None = None,
    usuario_uuid: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    resultado = await listar(db, cliente_uuid=cliente_uuid, usuario_uuid=usuario_uuid)
    return success_response(data=[v.model_dump() for v in resultado])


@router.get("/{venta_uuid}")
async def obtener_venta_endpoint(
    venta_uuid: UUID,
    db: AsyncSession = Depends(get_db),
):
    resultado = await obtener(db, str(venta_uuid))
    return success_response(data=resultado.model_dump())


@router.post("")
async def crear_venta_endpoint(
    datos: VentaCreate,
    usuario_actual=Depends(requiere_rol("Administrador", "Ventas/Caja")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await crear(db, usuario_actual.usuario, datos)
    return success_response(data=resultado.model_dump())