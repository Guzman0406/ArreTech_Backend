from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModelMixin
from app.core.database import Base


class DetalleVenta(Base, BaseModelMixin):
    __tablename__ = "detalle_venta"

    id_venta: Mapped[int] = mapped_column(Integer, ForeignKey("ventas.id"), nullable=False)
    id_producto: Mapped[int] = mapped_column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    __table_args__ = (
        CheckConstraint("cantidad > 0", name="ck_detalle_venta_cantidad_positiva"),
        CheckConstraint("precio_unitario >= 0", name="ck_detalle_venta_precio_no_negativo"),
    )