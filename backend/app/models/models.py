
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=True)

    diet = Column(String(30), nullable=False, default="veg")
    allergens = Column(JSON, nullable=False, default=list)
    city = Column(String(100), nullable=False)
    address = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    default_budget = Column(Numeric(10, 2), default=500)

    created_at = Column(DateTime(timezone=True), default=utc_now)


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(20), primary_key=True)
    name = Column(String(200), nullable=False)
    city = Column(String(100), nullable=False, index=True)
    cuisine = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    rating = Column(Float, nullable=True)
    open_hours = Column(String(100), nullable=True)
    is_open = Column(Boolean, nullable=False, default=True)
    price_band = Column(Integer, nullable=True)


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(20), primary_key=True)
    restaurant_id = Column(
        String(20),
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True,
    )
    name = Column(String(200), nullable=False)
    veg_type = Column(String(20), nullable=False)
    jain_friendly = Column(Boolean, nullable=False, default=False)
    spice_level = Column(Integer, nullable=True)
    allergens = Column(JSON, nullable=False, default=list)
    price = Column(Numeric(10, 2), nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=True)


class Cart(Base):
    __tablename__ = "carts"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now)


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "dish_id", name="uq_cart_dish"),
    )

    id = Column(String(36), primary_key=True)
    cart_id = Column(String(36), ForeignKey("carts.id"), nullable=False)
    dish_id = Column(String(20), ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    restaurant_id = Column(
        String(20),
        ForeignKey("restaurants.id"),
        nullable=False,
    )
    status = Column(String(30), nullable=False, default="PLACED")
    total_amount = Column(Numeric(10, 2), nullable=False)
    delivery_address = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now)


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(String(36), primary_key=True)
    order_id = Column(String(36), ForeignKey("orders.id"), nullable=False)
    dish_id = Column(String(20), ForeignKey("dishes.id"), nullable=False)
    dish_name = Column(String(200), nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    quantity = Column(Integer, nullable=False)


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    cart_id = Column(String(36), ForeignKey("carts.id"), nullable=False)
    cart_snapshot = Column(JSON, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
