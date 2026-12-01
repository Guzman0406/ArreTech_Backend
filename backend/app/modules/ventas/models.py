from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModelMixin
from app.core.database import Base


class Venta(Base, BaseModelMixin):
    __tablename__ = "ventas"

    id_cliente: Mapped[int | None] = mapped_column(Integer, ForeignKey("clientes.id"), nullable=True)
    id_usuario: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0, server_default="0")

    __table_args__ = (
        CheckConstraint("total >= 0", name="ck_ventas_total_no_negativo"),
    )