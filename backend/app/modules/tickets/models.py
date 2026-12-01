import enum
from decimal import Decimal
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModelMixin
from app.core.database import Base


class EstadoTicket(str, enum.Enum):
    recibido = "recibido"
    en_diagnostico = "en_diagnostico"
    en_reparacion = "en_reparacion"
    esperando_pieza = "esperando_pieza"
    terminado = "terminado"
    entregado = "entregado"
    cancelado = "cancelado"


class TicketServicio(Base, BaseModelMixin):
    __tablename__ = "tickets_servicio"

    id_cliente: Mapped[int] = mapped_column(Integer, ForeignKey("clientes.id"), nullable=False)
    id_usuario_apertura: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"), nullable=False)
    id_tecnico: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuarios.id"), nullable=True)
    descripcion_problema: Mapped[str] = mapped_column(Text, nullable=False)
    tipo_equipo: Mapped[str] = mapped_column(String(50), nullable=False)
    equipo_modelo: Mapped[str] = mapped_column(String(150), nullable=False)
    numero_serie: Mapped[str | None] = mapped_column(String(100), nullable=True)
    especificaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    estado: Mapped[EstadoTicket] = mapped_column(
        Enum(EstadoTicket, name="estado_ticket"),
        nullable=False,
        default=EstadoTicket.recibido,
        server_default=EstadoTicket.recibido.value,
    )
    fecha_entrega: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    costo_mano_obra: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0, server_default="0")
    costo_total: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    evidencias: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint("costo_mano_obra >= 0", name="ck_tickets_costo_mano_obra_no_negativo"),
        CheckConstraint("costo_total IS NULL OR costo_total >= 0", name="ck_tickets_costo_total_no_negativo"),
    )