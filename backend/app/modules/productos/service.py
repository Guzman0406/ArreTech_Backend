from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.modules.bitacora.repository import registrar_bitacora_sin_commit
from app.modules.productos.repository import (
    actualizar_producto,
    crear_producto,
    listar_productos,
    obtener_producto_por_nombre,
    obtener_producto_por_uuid,
)
from app.modules.productos.schemas import ProductoCreate, ProductoResponse, ProductoUpdate
from app.modules.usuarios.models import Usuario


def _a_respuesta(producto) -> ProductoResponse:
    return ProductoResponse(
        uuid=str(producto.uuid),
        nombre=producto.nombre,
        descripcion=producto.descripcion,
        categoria=producto.categoria,
        precio=producto.precio,
        stock_actual=producto.stock_actual,
        stock_minimo=producto.stock_minimo,
    )


async def listar(db: AsyncSession) -> list[ProductoResponse]:
    productos = await listar_productos(db)
    return [_a_respuesta(p) for p in productos]


async def obtener(db: AsyncSession, producto_uuid: str) -> ProductoResponse:
    producto = await obtener_producto_por_uuid(db, producto_uuid)
    if producto is None:
        raise NotFoundError("Producto no encontrado")

    return _a_respuesta(producto)


async def crear(db: AsyncSession, usuario_actual: Usuario, datos: ProductoCreate) -> ProductoResponse:
    if await obtener_producto_por_nombre(db, datos.nombre) is not None:
        raise ConflictError("Ya existe un producto con ese nombre")

    producto = crear_producto(
        db,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        categoria=datos.categoria,
        precio=datos.precio,
        stock_actual=datos.stock_actual,
        stock_minimo=datos.stock_minimo,
    )

    await db.flush()

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="crear",
        entidad="producto",
        entidad_uuid=str(producto.uuid),
        detalle=f"Producto creado: {producto.nombre} (precio {producto.precio}, stock {producto.stock_actual})",
    )

    await db.commit()
    await db.refresh(producto)

    return _a_respuesta(producto)


async def actualizar(
    db: AsyncSession, usuario_actual: Usuario, producto_uuid: str, datos: ProductoUpdate
) -> ProductoResponse:
    producto = await obtener_producto_por_uuid(db, producto_uuid)
    if producto is None:
        raise NotFoundError("Producto no encontrado")

    campos = datos.model_fields_set
    cambios = {}

    if "nombre" in campos:
        if datos.nombre is None:
            raise BadRequestError("El nombre no puede ser nulo")
        if datos.nombre != producto.nombre:
            existente = await obtener_producto_por_nombre(db, datos.nombre)
            if existente is not None and existente.id != producto.id:
                raise ConflictError("Ya existe un producto con ese nombre")
        cambios["nombre"] = datos.nombre

    if "descripcion" in campos:
        cambios["descripcion"] = datos.descripcion

    if "categoria" in campos:
        cambios["categoria"] = datos.categoria

    if "precio" in campos:
        if datos.precio is None:
            raise BadRequestError("El precio no puede ser nulo")
        cambios["precio"] = datos.precio

    if "stock_minimo" in campos:
        if datos.stock_minimo is None:
            raise BadRequestError("El stock minimo no puede ser nulo")
        cambios["stock_minimo"] = datos.stock_minimo

    producto = actualizar_producto(db, producto, cambios)

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="actualizar",
        entidad="producto",
        entidad_uuid=str(producto.uuid),
        detalle=f"Campos actualizados: {', '.join(cambios.keys())}",
    )

    await db.commit()
    await db.refresh(producto)

    return _a_respuesta(producto)