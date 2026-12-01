import pytest

from app.core.exceptions import ConflictError
from app.modules.bitacora.repository import listar_bitacora
from app.modules.productos.schemas import ProductoCreate, ProductoUpdate
from app.modules.productos.service import actualizar, crear
from app.modules.roles.repository import crear_rol, obtener_rol_por_nombre
from app.modules.usuarios.repository import crear_usuario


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
        correo="actor.productos@arretech.com",
        contrasena_hash="x",
        telefono=None,
    )
    await db.commit()
    await db.refresh(actor)
    return actor


async def test_crear_producto_registra_bitacora(db):
    actor = await _crear_admin_actor(db)

    datos = ProductoCreate(
        nombre="TEST Teclado Mecanico",
        descripcion=None,
        categoria=None,
        precio=500,
        stock_actual=10,
        stock_minimo=2,
    )

    resultado = await crear(db, actor, datos)
    assert resultado.stock_actual == 10

    entradas = await listar_bitacora(db, entidad="producto")
    assert any(e.entidad_uuid == resultado.uuid and e.accion == "crear" for e in entradas)


async def test_actualizar_producto_registra_bitacora(db):
    actor = await _crear_admin_actor(db)

    datos = ProductoCreate(
        nombre="TEST Mouse Gamer",
        descripcion=None,
        categoria=None,
        precio=300,
        stock_actual=5,
        stock_minimo=1,
    )
    creado = await crear(db, actor, datos)

    actualizado = await actualizar(db, actor, creado.uuid, ProductoUpdate(precio=350))
    assert actualizado.precio == 350

    entradas = await listar_bitacora(db, entidad="producto")
    assert any(e.entidad_uuid == creado.uuid and e.accion == "actualizar" for e in entradas)


async def test_crear_producto_nombre_duplicado_falla(db):
    actor = await _crear_admin_actor(db)

    datos = ProductoCreate(
        nombre="TEST Producto Duplicado",
        descripcion=None,
        categoria=None,
        precio=100,
        stock_actual=1,
        stock_minimo=1,
    )
    await crear(db, actor, datos)

    with pytest.raises(ConflictError):
        await crear(db, actor, datos)