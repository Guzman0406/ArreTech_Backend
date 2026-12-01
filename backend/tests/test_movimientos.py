from app.modules.bitacora.repository import listar_bitacora
from app.modules.movimientos.models import TipoMovimiento
from app.modules.movimientos.schemas import MovimientoCreate
from app.modules.movimientos.service import registrar
from app.modules.productos.repository import crear_producto, obtener_producto_por_id
from app.modules.roles.repository import crear_rol, obtener_rol_por_nombre
from app.modules.usuarios.repository import crear_usuario


async def _crear_bodega_actor(db):
    rol = await obtener_rol_por_nombre(db, "Bodega")
    if rol is None:
        rol = await crear_rol(db, "Bodega", "rol de prueba")

    actor = crear_usuario(
        db,
        id_rol=rol.id,
        numero_empleado=None,
        nombre="Bodega",
        apellido="Actor",
        correo="actor.bodega@arretech.com",
        contrasena_hash="x",
        telefono=None,
    )
    await db.commit()
    await db.refresh(actor)
    return actor


async def test_registrar_movimiento_entrada_registra_bitacora(db):
    actor = await _crear_bodega_actor(db)

    producto = crear_producto(
        db,
        nombre="TEST Cable Red",
        descripcion=None,
        categoria=None,
        precio=20,
        stock_actual=0,
        stock_minimo=0,
    )
    await db.commit()
    await db.refresh(producto)

    datos = MovimientoCreate(
        producto_uuid=str(producto.uuid),
        tipo_movimiento=TipoMovimiento.entrada,
        cantidad=10,
        referencia="Compra inicial de prueba",
    )

    resultado = await registrar(db, actor, datos)
    assert resultado.cantidad == 10

    producto_actualizado = await obtener_producto_por_id(db, producto.id)
    assert producto_actualizado.stock_actual == 10

    entradas = await listar_bitacora(db, entidad="movimiento")
    assert any(e.entidad_uuid == resultado.uuid for e in entradas)