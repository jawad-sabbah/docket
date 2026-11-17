from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class Organization(Base):

  __tablename__ = "organization"

  id: Mapped[UUID] = mapped_column(
          Uuid(as_uuid=True),
          primary_key=True,
          default=uuid4,
      )
  
  name: Mapped[str] = mapped_column(
    String(150),     
    nullable=False
  ) 

  slug: Mapped[str] = mapped_column(
    String(100),
    nullable=False,
    unique=True,
  )

  status: Mapped[str] = mapped_column(
    String(20),
    nullable=False,
    default="active",
    server_default=text("'active'")
  )

  created_at: Mapped[datetime] = mapped_column(
          DateTime(timezone=True),
          nullable=False,
          server_default=func.now(),
  )
  
  updated_at: Mapped[datetime] = mapped_column(
          DateTime(timezone=True),
          nullable=False,
          server_default=func.now(),
          onupdate=func.now(),
  )