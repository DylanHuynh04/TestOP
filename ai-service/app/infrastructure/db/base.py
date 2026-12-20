from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# All FastAPI-owned tables live exclusively in the `ingestion` schema.
INGESTION_SCHEMA = "ingestion"


class Base(DeclarativeBase):
    metadata = MetaData(schema=INGESTION_SCHEMA)

