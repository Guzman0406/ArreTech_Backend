from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.movimientos.models import TipoMovimiento
from app.modules.movimientos.repository import agregar_movimiento, listar_movimientos
from app.modules.movimientos.schemas import MovimientoCreate, MovimientoResponse
from app.modules.productos.repository import obtener_producto_por_id, obtener_producto_por_uuid
from app.modules.usuarios.models import Usuario
from app.modules.usuarios.repository import obtener_usuario_por_id
from app.modules.bitacora.repository import registrar_bitacora_sin_commit


def _a_respuesta(movimiento, producto, usuario) -> MovimientoResponse:
    return MovimientoResponse(
        uuid=str(movimiento.uuid),
        fecha_creacion=movimiento.created_at,
        producto_uuid=str(producto.uuid),
        producto_nombre=producto.nombre,
        usuario_uuid=str(usuario.uuid),
        usuario_nombre=f"{usuario.nombre} {usuario.apellido}",
        tipo_movimiento=movimiento.tipo_movimiento,
        cantidad=movimiento.cantidad,
        referencia=movimiento.referencia,
    )


async def listar(
    db: AsyncSession,
    *,
    producto_uuid: str | None = None,
    tipo_movimiento: TipoMovimiento | None = None,
) -> list[MovimientoResponse]:
    id_producto = None
    if producto_uuid is not None:
        producto_filtro = await obtener_producto_por_uuid(db, producto_uuid)
        if producto_filtro is None:
            raise NotFoundError("Producto no encontrado")
        id_producto = producto_filtro.id

    movimientos = await listar_movimientos(db, id_producto=id_producto, tipo_movimiento=tipo_movimiento)

    resultado = []
    for movimiento in movimientos:
        producto = await obtener_producto_por_id(db, movimiento.id_producto)
        usuario = await obtener_usuario_por_id(db, movimiento.id_usuario)
        resultado.append(_a_respuesta(movimiento, producto, usuario))    
    return resultado


async def registrar(db: AsyncSession, usuario_actual: Usuario, datos: MovimientoCreate) -> MovimientoResponse:
    producto = await obtener_producto_por_uuid(db, datos.producto_uuid)
    if producto is None:
        raise NotFoundError("Producto no encontrado")

    if datos.tipo_movimiento == TipoMovimiento.salida:
        if producto.stock_actual < datos.cantidad:
            raise ConflictError("No hay stock suficiente para esta salida")
        producto.stock_actual -= datos.cantidad
    else:
        producto.stock_actual += datos.cantidad

    movimiento = agregar_movimiento(
        db,
        id_producto=producto.id,
        id_usuario=usuario_actual.id,
        tipo_movimiento=datos.tipo_movimiento,
        cantidad=datos.cantidad,
        referencia=datos.referencia,
    )

    await db.flush()

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="registrar",
        entidad="movimiento",
        entidad_uuid=str(movimiento.uuid),
        detalle=f"{datos.tipo_movimiento.value} de {datos.cantidad} unidad(es) de {producto.nombre}",
    )

    await db.commit()
    await db.refresh(producto)
    await db.refresh(movimiento)

    return _a_respuesta(movimiento, producto, usuario_actual)