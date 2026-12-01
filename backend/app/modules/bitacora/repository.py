from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bitacora.models import Bitacora


def registrar_bitacora_sin_commit(
    db: AsyncSession,
    *,
    id_usuario: int,
    accion: str,
    entidad: str,
    entidad_uuid: str,
    detalle: str | None = None,
) -> Bitacora:
    entrada = Bitacora(
        id_usuario=id_usuario,
        accion=accion,
        entidad=entidad,
        entidad_uuid=entidad_uuid,
        detalle=detalle,
    )
    db.add(entrada)
    return entrada


async def listar_bitacora(
    db: AsyncSession,
    *,
    entidad: str | None = None,
    id_usuario: int | None = None,
) -> list[Bitacora]:
    stmt = select(Bitacora)

    if entidad is not None:
        stmt = stmt.where(Bitacora.entidad == entidad)
    if id_usuario is not None:
        stmt = stmt.where(Bitacora.id_usuario == id_usuario)

    stmt = stmt.order_by(Bitacora.created_at.desc())

    resultado = await db.execute(stmt)
    return list(resultado.scalars().all())
