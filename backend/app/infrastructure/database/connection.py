from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


# Read Docket's existing environment configuration
env_path = Path(__file__).resolve().parents[4] / "infrastructure" / ".env"
env = dotenv_values(env_path)

# Configure the local PostgreSQL connection
database_url = URL.create(
    drivername="postgresql+psycopg",
    username=env["POSTGRES_USER"],
    password=env["POSTGRES_PASSWORD"],
    host="localhost",
    port=5433,
    database=env["POSTGRES_DB"],
)

engine = create_engine(database_url, pool_pre_ping=True)
