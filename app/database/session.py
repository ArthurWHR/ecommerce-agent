"""数据库连接与会话管理。"""

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import Base

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "ecommerce.db"
DEFAULT_DATABASE_URL = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"


def create_db_engine(database_url: str = DEFAULT_DATABASE_URL) -> Engine:
    return create_engine(database_url)


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db(target_engine: Engine | None = None) -> None:
    """建表。SQLite 文件不存在时自动创建。"""
    db_engine = target_engine or engine
    database = db_engine.url.database
    if database and database != ":memory:":
        Path(database).parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=db_engine)


def get_session() -> Iterator[Session]:
    """FastAPI 依赖：每个请求一个 Session。"""
    with SessionLocal() as session:
        yield session
