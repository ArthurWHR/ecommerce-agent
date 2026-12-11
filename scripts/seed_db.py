"""初始化数据库并写入模拟数据。

用法：
    uv run python -m scripts.seed_db
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.database.models import Logistics, Order, OrderItem, Product, User
from app.database.session import SessionLocal, init_db


def seed(session: Session) -> bool:
    """写入模拟数据；已有数据时返回 False。"""
    if session.get(User, 1) is not None:
        return False

    users = [
        User(id=1, name="小明"),
        User(id=2, name="小红"),
    ]
    products = [
        Product(id="P100", name="无线耳机", price=299.0, stock=50, description="主动降噪，续航 30 小时"),
        Product(id="P200", name="保温杯", price=89.0, stock=100, description="500ml，316 不锈钢"),
        Product(id="P300", name="机械键盘", price=499.0, stock=20, description="87 键，青轴"),
    ]
    orders = [
        Order(
            id="A100",
            user_id=1,
            status="已发货",
            total_amount=388.0,
            created_at=datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc),
        ),
        Order(
            id="A101",
            user_id=1,
            status="待发货",
            total_amount=499.0,
            created_at=datetime(2026, 12, 5, 14, 30, tzinfo=timezone.utc),
        ),
        Order(
            id="A200",
            user_id=2,
            status="已完成",
            total_amount=299.0,
            created_at=datetime(2026, 11, 20, 9, 15, tzinfo=timezone.utc),
        ),
    ]
    order_items = [
        OrderItem(order_id="A100", product_id="P100", quantity=1, unit_price=299.0),
        OrderItem(order_id="A100", product_id="P200", quantity=1, unit_price=89.0),
        OrderItem(order_id="A101", product_id="P300", quantity=1, unit_price=499.0),
        OrderItem(order_id="A200", product_id="P100", quantity=1, unit_price=299.0),
    ]
    logistics = [
        Logistics(
            order_id="A100",
            tracking_no="SF123456789",
            status="运输中",
            current_node="杭州转运中心",
        ),
        Logistics(
            order_id="A200",
            tracking_no="YT987654321",
            status="已签收",
            current_node="上海市浦东新区",
        ),
    ]

    session.add_all(users + products + orders + order_items + logistics)
    session.commit()
    return True


def main() -> None:
    init_db()
    with SessionLocal() as session:
        seeded = seed(session)
    print("已写入模拟数据" if seeded else "数据库已有数据，跳过")


if __name__ == "__main__":
    main()
