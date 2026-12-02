from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import hashear_contrasena
from app.modules.bitacora.repository import registrar_bitacora_sin_commit
from app.modules.roles.repository import obtener_rol_por_id, obtener_rol_por_uuid, obtener_rol_por_nombre
from app.modules.usuarios.models import Usuario
from app.modules.usuarios.repository import (
    actualizar_usuario,
    crear_usuario,
    eliminar_usuario,
    listar_usuarios,
    obtener_usuario_por_correo,
    obtener_usuario_por_numero_empleado,
    obtener_usuario_por_uuid,
)
from app.modules.usuarios.schemas import UsuarioCreate, UsuarioResponse, UsuarioUpdate
from app.modules.usuarios.repository import listar_usuarios_por_rol
from app.modules.usuarios.schemas import TecnicoResponse

def _a_respuesta(usuario, rol_nombre: str) -> UsuarioResponse:
    return UsuarioResponse(
        uuid=str(usuario.uuid),
        numero_empleado=usuario.numero_empleado,
        nombre=usuario.nombre,
        apellido=usuario.apellido,
        correo=usuario.correo,
        telefono=usuario.telefono,
        estado=usuario.estado,
        rol=rol_nombre,
    )


async def listar(db: AsyncSession) -> list[UsuarioResponse]:
    usuarios = await listar_usuarios(db)
    resultado = []
    for usuario in usuarios:
        rol = await obtener_rol_por_id(db, usuario.id_rol)
        resultado.append(_a_respuesta(usuario, rol.nombre))
    return resultado


async def obtener(db: AsyncSession, usuario_uuid: str) -> UsuarioResponse:
    usuario = await obtener_usuario_por_uuid(db, usuario_uuid)
    if usuario is None:
        raise NotFoundError("Usuario no encontrado")

    rol = await obtener_rol_por_id(db, usuario.id_rol)
    return _a_respuesta(usuario, rol.nombre)


async def crear(db: AsyncSession, usuario_actual: Usuario, datos: UsuarioCreate) -> UsuarioResponse:
    rol = await obtener_rol_por_uuid(db, datos.rol_uuid)
    if rol is None:
        raise NotFoundError("El rol indicado no existe")

    if await obtener_usuario_por_correo(db, datos.correo) is not None:
        raise ConflictError("Ya existe un usuario con ese correo")

    if datos.numero_empleado is not None:
        if await obtener_usuario_por_numero_empleado(db, datos.numero_empleado) is not None:
            raise ConflictError("Ya existe un usuario con ese numero de empleado")

    contrasena_hash = hashear_contrasena(datos.contrasena)

    usuario = crear_usuario(
        db,
        id_rol=rol.id,
        numero_empleado=datos.numero_empleado,
        nombre=datos.nombre,
        apellido=datos.apellido,
        correo=datos.correo,
        contrasena_hash=contrasena_hash,
        telefono=datos.telefono,
    )

    await db.flush()

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="crear",
        entidad="usuario",
        entidad_uuid=str(usuario.uuid),
        detalle=f"Usuario creado: {usuario.correo}",
    )

    await db.commit()
    await db.refresh(usuario)

    return _a_respuesta(usuario, rol.nombre)


async def actualizar(
    db: AsyncSession, usuario_actual: Usuario, usuario_uuid: str, datos: UsuarioUpdate
) -> UsuarioResponse:
    usuario = await obtener_usuario_por_uuid(db, usuario_uuid)
    if usuario is None:
        raise NotFoundError("Usuario no encontrado")

    campos = datos.model_fields_set
    cambios = {}

    if "rol_uuid" in campos:
        if datos.rol_uuid is None:
            raise BadRequestError("El rol no puede ser nulo")
        rol_nuevo = await obtener_rol_por_uuid(db, datos.rol_uuid)
        if rol_nuevo is None:
            raise NotFoundError("El rol indicado no existe")
        cambios["id_rol"] = rol_nuevo.id

    if "numero_empleado" in campos:
        if datos.numero_empleado is not None:
            existente = await obtener_usuario_por_numero_empleado(db, datos.numero_empleado)
            if existente is not None and existente.id != usuario.id:
                raise ConflictError("Ya existe un usuario con ese numero de empleado")
        cambios["numero_empleado"] = datos.numero_empleado

    if "nombre" in campos:
        if datos.nombre is None:
            raise BadRequestError("El nombre no puede ser nulo")
        cambios["nombre"] = datos.nombre

    if "apellido" in campos:
        if datos.apellido is None:
            raise BadRequestError("El apellido no puede ser nulo")
        cambios["apellido"] = datos.apellido

    if "telefono" in campos:
        cambios["telefono"] = datos.telefono

    if "estado" in campos:
        if datos.estado is None:
            raise BadRequestError("El estado no puede ser nulo")
        cambios["estado"] = datos.estado

    usuario = actualizar_usuario(db, usuario, cambios)

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="actualizar",
        entidad="usuario",
        entidad_uuid=str(usuario.uuid),
        detalle=f"Campos actualizados: {', '.join(cambios.keys())}",
    )

    await db.commit()
    await db.refresh(usuario)

    rol = await obtener_rol_por_id(db, usuario.id_rol)
    return _a_respuesta(usuario, rol.nombre)


async def eliminar(db: AsyncSession, usuario_actual: Usuario, usuario_uuid: str) -> None:
    usuario = await obtener_usuario_por_uuid(db, usuario_uuid)
    if usuario is None:
        raise NotFoundError("Usuario no encontrado")

    eliminar_usuario(usuario)

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="eliminar",
        entidad="usuario",
        entidad_uuid=str(usuario.uuid),
        detalle=f"Usuario dado de baja: {usuario.correo}",
    )

    await db.commit()


async def listar_tecnicos(db: AsyncSession) -> list[TecnicoResponse]:
    rol = await obtener_rol_por_nombre(db, "Técnicos")
    if rol is None:
        return []

    tecnicos = await listar_usuarios_por_rol(db, rol.id)
    return [TecnicoResponse(uuid=str(t.uuid), nombre=t.nombre, apellido=t.apellido) for t in tecnicos]