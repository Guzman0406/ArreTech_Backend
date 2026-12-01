from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModelMixin
from app.core.database import Base


class Bitacora(Base, BaseModelMixin):
    __tablename__ = "bitacora"

    id_usuario: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"), nullable=False)
    accion: Mapped[str] = mapped_column(String(50), nullable=False)
    entidad: Mapped[str] = mapped_column(String(50), nullable=False)
    entidad_uuid: Mapped[str] = mapped_column(String(36), nullable=False)
    detalle: Mapped[str | None] = mapped_column(Text, nullable=True)