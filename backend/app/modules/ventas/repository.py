from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ventas.detalle_models import DetalleVenta
from app.modules.ventas.models import Venta

async def obtener_venta_por_uuid(db: AsyncSession, venta_uuid: str) -> Venta | None:
    stmt = select(Venta).where(Venta.uuid == venta_uuid, Venta.deleted_at.is_(None))
    resultado = await db.execute(stmt)
    return resultado.scalar_one_or_none()

async def listar_ventas(
    db: AsyncSession,
    *, 
    id_cliente: int | None = None,
    id_usuario: int | None = None,
) -> list[Venta]:
    stmt = select(Venta).where(Venta.deleted_at.is_(None))

    if id_cliente is not None:
        stmt = stmt.where(Venta.id_cliente == id_cliente)
    
    if id_usuario is not None:
        stmt = stmt.where(Venta.id_usuario == id_usuario)

    stmt = stmt.order_by(Venta.created_at.desc())
    resultado = await db.execute(stmt)

    return list(resultado.scalars().all())


def crear_venta_sin_commit(
    db: AsyncSession, 
    *, 
    id_cliente: int | None, 
    id_usuario: int
    ) -> Venta:
    venta = Venta(
        id_cliente=id_cliente, 
        id_usuario=id_usuario, 
        total=0)
    db.add(venta)
    return venta


"""Baby, hoy sí que me puse yo pa' ti
Porque así, freaky, fue que tú me bailaste a mí
Moviéndote, twerking, de espalda te vi el G string
I'm sorry si fresquito me puse al verte así

Erótico se puso el encuentro entre tú y yo
Olvida si es correcto y el momento vivételo
Si a mí, mami, tú me permites fluir
Verá' que fácil yo te llevo al éxtasis

No queda casi
Pa' que cierren esto aquí
Y hagamo' horny
¿Qué es lo que hacemo' aquí?

¿Por qué tú me bailas así
Como si estuviéramos en la cama?
Qué rica te tienes que sentir
Desnuíta', sin nada"""


def aplicar_cambios_venta_sin_commit(venta: Venta, cambios: dict) -> None:
    for campo, valor in cambios.items():
        setattr(venta, campo, valor)


async def listar_detalle_por_venta(db: AsyncSession, id_venta: int) -> list[DetalleVenta]:
    stmt = select(DetalleVenta).where(
        DetalleVenta.id_venta == id_venta,
        DetalleVenta.deleted_at.is_(None),
    )
    resultado = await db.execute(stmt)
    return list(resultado.scalars().all())


def agregar_detalle_venta(
    db: AsyncSession,
    *,
    id_venta: int,
    id_producto: int,
    cantidad: int,
    precio_unitario: Decimal,
) -> DetalleVenta:
    detalle = DetalleVenta(
        id_venta=id_venta,
        id_producto=id_producto,
        cantidad=cantidad,
        precio_unitario=precio_unitario,
    )
    db.add(detalle)
    return detalle
