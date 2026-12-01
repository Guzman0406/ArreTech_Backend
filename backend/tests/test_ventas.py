import pytest

from app.core.exceptions import ConflictError
from app.modules.productos.repository import crear_producto, obtener_producto_por_id
from app.modules.roles.repository import crear_rol, obtener_rol_por_nombre
from app.modules.usuarios.repository import crear_usuario
from app.modules.ventas.schemas import ItemVenta, VentaCreate
from app.modules.ventas.service import crear as crear_venta


async def _crear_usuario_prueba(db):
    rol = await obtener_rol_por_nombre(db, "Ventas/Caja")
    if rol is None:
        rol = await crear_rol(db, "Ventas/Caja", "rol de prueba")

    return await crear_usuario(
        db,
        id_rol=rol.id,
        numero_empleado=None,
        nombre="Test",
        apellido="Caja",
        correo="test.venta@arretech.com",
        contrasena_hash="x",
        telefono=None,
    )


async def test_crear_venta_descuenta_stock_y_calcula_total(db):
    usuario = await _crear_usuario_prueba(db)
    producto = await crear_producto(
        db,
        nombre="TEST Mouse",
        descripcion=None,
        categoria=None,
        precio=100,
        stock_actual=5,
        stock_minimo=1,
    )

    datos = VentaCreate(cliente_uuid=None, items=[ItemVenta(producto_uuid=str(producto.uuid), cantidad=2)])

    resultado = await crear_venta(db, usuario, datos)

    assert resultado.total == 200
    assert len(resultado.detalle) == 1
    assert resultado.detalle[0].cantidad == 2

    producto_actualizado = await obtener_producto_por_id(db, producto.id)
    assert producto_actualizado.stock_actual == 3


async def test_crear_venta_sin_stock_suficiente_no_descuenta_nada(db):
    usuario = await _crear_usuario_prueba(db)
    producto = await crear_producto(
        db,
        nombre="TEST Teclado",
        descripcion=None,
        categoria=None,
        precio=50,
        stock_actual=1,
        stock_minimo=1,
    )

    datos = VentaCreate(cliente_uuid=None, items=[ItemVenta(producto_uuid=str(producto.uuid), cantidad=5)])

    with pytest.raises(ConflictError):
        await crear_venta(db, usuario, datos)

    producto_actualizado = await obtener_producto_por_id(db, producto.id)
    assert producto_actualizado.stock_actual == 1