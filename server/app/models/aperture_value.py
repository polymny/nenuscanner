from __future__ import annotations

from sqlalchemy import Float, String
from sqlalchemy.orm import Mapped, mapped_column

from ...db import Base


class ApertureValue(Base):
    __tablename__ = 'aperture_value'

    id: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[float] = mapped_column(Float, nullable=False, unique=True)
    # What the camera driver is given to apply it (gphoto2 label).
    raw_value: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    def __repr__(self) -> str:
        return f'ApertureValue(id={self.id!r}, value={self.value!r}, raw_value={self.raw_value!r})'
