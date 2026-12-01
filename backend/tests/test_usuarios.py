import pytest

from app.core.exceptions import ConflictError
from app.modules.bitacora.repository import listar_bitacora
from app.modules.roles.repository import crear_rol, obtener_rol_por_nombre
from app.modules.usuarios.repository import crear_usuario
from app.modules.usuarios.schemas import UsuarioCreate
from app.modules.usuarios.service import crear, eliminar


async def _crear_admin_actor(db):
    rol = await obtener_rol_por_nombre(db, "Administrador")
    if rol is None:
        rol = await crear_rol(db, "Administrador", "rol de prueba")

    actor = crear_usuario(
        db,
        id_rol=rol.id,
        numero_empleado=None,
        nombre="Admin",
        apellido="Actor",
        correo="actor.usuarios@arretech.com",
        contrasena_hash="x",
        telefono=None,
    )
    await db.commit()
    await db.refresh(actor)
    return actor, rol


async def test_crear_usuario_registra_bitacora(db):
    actor, rol = await _crear_admin_actor(db)

    datos = UsuarioCreate(
        rol_uuid=str(rol.uuid),
        numero_empleado="EMP-TEST-1",
        nombre="Nuevo",
        apellido="Empleado",
        correo="nuevo.empleado@arretech.com",
        contrasena="clave123",
        telefono=None,
    )

    resultado = await crear(db, actor, datos)
    assert resultado.correo == "nuevo.empleado@arretech.com"

    entradas = await listar_bitacora(db, entidad="usuario")
    assert any(e.entidad_uuid == resultado.uuid and e.accion == "crear" for e in entradas)


async def test_crear_usuario_correo_duplicado_falla(db):
    actor, rol = await _crear_admin_actor(db)

    datos = UsuarioCreate(
        rol_uuid=str(rol.uuid),
        numero_empleado=None,
        nombre="Dup",
        apellido="Correo",
        correo=actor.correo,
        contrasena="clave123",
        telefono=None,
    )

    with pytest.raises(ConflictError):
        await crear(db, actor, datos)


async def test_eliminar_usuario_registra_bitacora(db):
    actor, rol = await _crear_admin_actor(db)

    datos = UsuarioCreate(
        rol_uuid=str(rol.uuid),
        numero_empleado=None,
        nombre="Borrar",
        apellido="Me",
        correo="borrar.me@arretech.com",
        contrasena="clave123",
        telefono=None,
    )
    creado = await crear(db, actor, datos)

    await eliminar(db, actor, creado.uuid)

    entradas = await listar_bitacora(db, entidad="usuario")
    assert any(e.entidad_uuid == creado.uuid and e.accion == "eliminar" for e in entradas)