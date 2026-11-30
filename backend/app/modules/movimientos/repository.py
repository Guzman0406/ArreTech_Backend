from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.movimientos.models import MovimientoInventario, TipoMovimiento

async def listar_movimientos(
    db: AsyncSession,
    *, 
    id_producto: int | None = None,
    tipo_movimiento: TipoMovimiento | None = None,
) -> list[MovimientoInventario]:
    stmt = select(MovimientoInventario).where(MovimientoInventario.deleted_at.is_(None))

    if id_producto is not None:
        stmt = stmt.where(MovimientoInventario.id_producto == id_producto)
    
    if tipo_movimiento is not None:
        stmt = stmt.where(MovimientoInventario.tipo_movimiento == tipo_movimiento)

    stmt = stmt.order_by(MovimientoInventario.created_at.desc())

    resultado = await db.execute(stmt)
    return list(resultado.scalars().all())


def agregar_movimiento(
    db: AsyncSession,
    *, 
    id_producto: int,
    id_usuario:int,
    tipo_movimiento: TipoMovimiento,
    cantidad: int,
    referencia: str | None
) -> MovimientoInventario:
    movimiento = MovimientoInventario(
        id_producto=id_producto,
        id_usuario=id_usuario,
        tipo_movimiento=tipo_movimiento,
        cantidad=cantidad,
        referencia=referencia
    )
    
    db.add(movimiento)
    return movimiento

