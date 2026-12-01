from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.clientes.repository import obtener_cliente_por_id, obtener_cliente_por_uuid
from app.modules.movimientos.models import TipoMovimiento
from app.modules.movimientos.repository import agregar_movimiento
from app.modules.productos.repository import obtener_producto_por_id, obtener_producto_por_uuid
from app.modules.usuarios.models import Usuario
from app.modules.usuarios.repository import obtener_usuario_por_id, obtener_usuario_por_uuid
from app.modules.ventas.detalle_models import DetalleVenta
from app.modules.ventas.models import Venta
from app.modules.ventas.repository import (
    agregar_detalle_venta,
    aplicar_cambios_venta_sin_commit,
    crear_venta_sin_commit,
    listar_detalle_por_venta,
    listar_ventas,
    obtener_venta_por_uuid,
)
from app.modules.ventas.schemas import DetalleVentaResponse, VentaCreate, VentaResponse
from app.modules.bitacora.repository import registrar_bitacora_sin_commit


async def _detalle_a_respuesta(db: AsyncSession, detalle: DetalleVenta) -> DetalleVentaResponse:
    producto = await obtener_producto_por_id(db, detalle.id_producto)
    return DetalleVentaResponse(
        uuid=str(detalle.uuid),
        producto_uuid=str(producto.uuid),
        producto_nombre=producto.nombre,
        cantidad=detalle.cantidad,
        precio_unitario=detalle.precio_unitario,
    )


async def _venta_a_respuesta(db: AsyncSession, venta: Venta) -> VentaResponse:
    cliente_uuid = None
    cliente_nombre = None
    if venta.id_cliente is not None:
        cliente = await obtener_cliente_por_id(db, venta.id_cliente)
        cliente_uuid = str(cliente.uuid)
        cliente_nombre = cliente.nombre

    usuario = await obtener_usuario_por_id(db, venta.id_usuario)
    detalles = await listar_detalle_por_venta(db, venta.id)

    detalle_respuesta = []
    for detalle in detalles:
        detalle_respuesta.append(await _detalle_a_respuesta(db, detalle))

    return VentaResponse(
        uuid=str(venta.uuid),
        fecha_creacion=venta.created_at,
        cliente_uuid=cliente_uuid,
        cliente_nombre=cliente_nombre,
        usuario_uuid=str(usuario.uuid),
        usuario_nombre=f"{usuario.nombre} {usuario.apellido}",
        total=venta.total,
        detalle=detalle_respuesta,
    )


async def listar(
    db: AsyncSession,
    *,
    cliente_uuid: str | None = None,
    usuario_uuid: str | None = None,
) -> list[VentaResponse]:
    id_cliente = None

    if cliente_uuid is not None:
        cliente = await obtener_cliente_por_uuid(db, cliente_uuid)
        if cliente is None:
            raise NotFoundError("Cliente no encontrado")
        id_cliente = cliente.id

    id_usuario = None
    if usuario_uuid is not None:
        usuario = await obtener_usuario_por_uuid(db, usuario_uuid)
        if usuario is None:
            raise NotFoundError("Usuario no encontrado")
        id_usuario = usuario.id

    ventas = await listar_ventas(db, id_cliente=id_cliente, id_usuario=id_usuario)

    resultado = []
    for venta in ventas:
        resultado.append(await _venta_a_respuesta(db, venta))

    return resultado


async def obtener(db: AsyncSession, venta_uuid: str) -> VentaResponse:
    venta = await obtener_venta_por_uuid(db, venta_uuid)

    if venta is None:
        raise NotFoundError("Venta no encontrada")

    return await _venta_a_respuesta(db, venta)


async def crear(db: AsyncSession, usuario_actual: Usuario, datos: VentaCreate) -> VentaResponse:
    if not datos.items:
        raise ConflictError("La venta debe tener al menos una pieza")

    id_cliente = None
    if datos.cliente_uuid is not None:
        cliente = await obtener_cliente_por_uuid(db, datos.cliente_uuid)
        if cliente is None:
            raise NotFoundError("Cliente no encontrado")
        id_cliente = cliente.id

    venta = crear_venta_sin_commit(db, id_cliente=id_cliente, id_usuario=usuario_actual.id)
    await db.flush()

    total = Decimal("0")

    for item in datos.items:
        producto = await obtener_producto_por_uuid(db, item.producto_uuid)
        if producto is None:
            raise NotFoundError(f"Producto no encontrado: {item.producto_uuid}")

        if producto.stock_actual < item.cantidad:
            raise ConflictError(f"No hay stock suficiente de {producto.nombre}")

        producto.stock_actual -= item.cantidad

        agregar_detalle_venta(
            db,
            id_venta=venta.id,
            id_producto=producto.id,
            cantidad=item.cantidad,
            precio_unitario=producto.precio,
        )

        agregar_movimiento(
            db,
            id_producto=producto.id,
            id_usuario=usuario_actual.id,
            tipo_movimiento=TipoMovimiento.salida,
            cantidad=item.cantidad,
            referencia=f"Venta directa {venta.uuid}",
        )

        total += producto.precio * item.cantidad

    aplicar_cambios_venta_sin_commit(venta, {"total": total})

    registrar_bitacora_sin_commit(
        db,
        id_usuario=usuario_actual.id,
        accion="crear",
        entidad="venta",
        entidad_uuid=str(venta.uuid),
        detalle=f"Venta por un total de {total}",
    )

    await db.commit()
    await db.refresh(venta)

    return await _venta_a_respuesta(db, venta)