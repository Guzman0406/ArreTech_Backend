from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bitacora.repository import listar_bitacora
from app.modules.bitacora.schemas import BitacoraResponse
from app.modules.usuarios.repository import obtener_usuario_por_id, obtener_usuario_por_uuid
from app.core.exceptions import NotFoundError


async def listar(
    db: AsyncSession,
    *,
    entidad: str | None = None,
    usuario_uuid: str | None = None,
) -> list[BitacoraResponse]:

    id_usuario = None
    if usuario_uuid is not None:
        usuario_filtro = await obtener_usuario_por_uuid(db, usuario_uuid)
        if usuario_filtro is None:
            raise NotFoundError("Usuario no encontrado")
        id_usuario = usuario_filtro.id

    entradas = await listar_bitacora(db, entidad=entidad, id_usuario=id_usuario)

    resultado = []
    for entrada in entradas:
        usuario = await obtener_usuario_por_id(db, entrada.id_usuario)
        resultado.append(
            BitacoraResponse(
                uuid=str(entrada.uuid),
                usuario_uuid=str(usuario.uuid),
                usuario_nombre=f"{usuario.nombre} {usuario.apellido}",
                accion=entrada.accion,
                entidad=entrada.entidad,
                entidad_uuid=entrada.entidad_uuid,
                detalle=entrada.detalle,
                fecha=entrada.created_at,
            )
        )
    return resultado