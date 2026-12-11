import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from app.database.models import Base, Logistics, Order, Product, User
from app.database.session import create_db_engine, init_db
from scripts.seed_db import seed


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_seed_inserts_mock_data(session: Session) -> None:
    assert seed(session) is True

    assert len(session.scalars(select(User)).all()) == 2
    assert len(session.scalars(select(Product)).all()) == 3
    assert len(session.scalars(select(Order)).all()) == 3
    assert len(session.scalars(select(Logistics)).all()) == 2


def test_seed_is_idempotent(session: Session) -> None:
    assert seed(session) is True
    assert seed(session) is False

    assert len(session.scalars(select(Product)).all()) == 3


def test_order_items_relationship(session: Session) -> None:
    seed(session)

    order = session.get(Order, "A100")

    assert order is not None
    assert order.status == "已发货"
    assert len(order.items) == 2
    assert {item.product_id for item in order.items} == {"P100", "P200"}


def test_logistics_lookup_by_order_id(session: Session) -> None:
    seed(session)

    logistics = session.scalar(
        select(Logistics).where(Logistics.order_id == "A100")
    )

    assert logistics is not None
    assert logistics.tracking_no == "SF123456789"
    assert logistics.status == "运输中"


def test_product_fields(session: Session) -> None:
    seed(session)

    product = session.get(Product, "P100")

    assert product is not None
    assert product.name == "无线耳机"
    assert product.price == 299.0
    assert product.stock == 50


def test_init_db_creates_tables(tmp_path) -> None:
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    engine = create_db_engine(url)

    init_db(engine)

    table_names = inspect(engine).get_table_names()
    assert {"users", "products", "orders", "order_items", "logistics"} <= set(table_names)
