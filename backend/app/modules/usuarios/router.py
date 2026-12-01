from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import requiere_rol
from app.core.responses import success_response
from app.modules.usuarios.schemas import UsuarioCreate, UsuarioUpdate
from app.modules.usuarios.service import actualizar, crear, eliminar, listar, listar_tecnicos, obtener

router = APIRouter(prefix="/api/v1/usuarios", tags=["Usuarios"])


@router.get("", dependencies=[Depends(requiere_rol("Administrador"))])
async def listar_usuarios_endpoint(db: AsyncSession = Depends(get_db)):
    resultado = await listar(db)
    return success_response(data=[u.model_dump() for u in resultado])


@router.get("/tecnicos", dependencies=[Depends(requiere_rol("Administrador", "Ventas/Caja", "Técnicos"))])
async def listar_tecnicos_endpoint(db: AsyncSession = Depends(get_db)):
    resultado = await listar_tecnicos(db)
    return success_response(data=[t.model_dump() for t in resultado])


@router.post("", dependencies=[Depends(requiere_rol("Administrador"))])
async def crear_usuario_endpoint(
    datos: UsuarioCreate,
    usuario_actual=Depends(requiere_rol("Administrador")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await crear(db, usuario_actual.usuario, datos)
    return success_response(data=resultado.model_dump())


@router.get("/{usuario_uuid}", dependencies=[Depends(requiere_rol("Administrador"))])
async def obtener_usuario_endpoint(
    usuario_uuid: UUID,
    db: AsyncSession = Depends(get_db),
):
    resultado = await obtener(db, str(usuario_uuid))
    return success_response(data=resultado.model_dump())


@router.patch("/{usuario_uuid}", dependencies=[Depends(requiere_rol("Administrador"))])
async def actualizar_usuario_endpoint(
    usuario_uuid: UUID,
    datos: UsuarioUpdate,
    usuario_actual=Depends(requiere_rol("Administrador")),
    db: AsyncSession = Depends(get_db),
):
    resultado = await actualizar(db, usuario_actual.usuario, str(usuario_uuid), datos)
    return success_response(data=resultado.model_dump())


@router.delete("/{usuario_uuid}", dependencies=[Depends(requiere_rol("Administrador"))])
async def eliminar_usuario_endpoint(
    usuario_uuid: UUID,
    usuario_actual=Depends(requiere_rol("Administrador")),
    db: AsyncSession = Depends(get_db),
):
    await eliminar(db, usuario_actual.usuario, str(usuario_uuid))
    return success_response(message="Usuario dado de baja correctamente")