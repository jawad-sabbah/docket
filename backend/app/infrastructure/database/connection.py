from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from app.core.config import settings

database_url = URL.create(
    drivername="postgresql+psycopg",
    username=settings["POSTGRES_USER"],
    password=settings["POSTGRES_PASSWORD"],
    host=settings.get("DB_HOST", "127.0.0.1"),
    port=int(settings.get("DB_PORT", "5433")),
    database=settings["POSTGRES_DB"],
)

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 5},
)
