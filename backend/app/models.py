from secrets import token_urlsafe
from sqlalchemy import String, Integer, Float, Boolean, JSON, ForeignKey, Column
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def key():
    return Column(String, primary_key=True, default=lambda: token_urlsafe(18))


def owner(unique=False):
    return Column(
        String, ForeignKey("users.id"), nullable=False, index=True, unique=unique
    )


class Restaurant(Base):
    __tablename__ = "restaurants"
    id = Column(String, primary_key=True)
    name = Column(String)
    city = Column(String, index=True)
    cuisine = Column(String)
    description = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean)
    price_band = Column(Integer)


class Dish(Base):
    __tablename__ = "dishes"
    id = Column(String, primary_key=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), index=True)
    name = Column(String)
    veg_type = Column(String)
    jain_friendly = Column(Boolean)
    spice_level = Column(Integer)
    allergens = Column(JSON)
    price = Column(Integer)
    prep_minutes = Column(Integer)
    rating = Column(Float)


class User(Base):
    __tablename__ = "users"
    id = key()
    email = Column(String, unique=True)
    password_hash = Column(String)
    name = Column(String)
    address = Column(String)
    city = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    diet = Column(String)
    allergens = Column(JSON)
    budget = Column(Integer)
    revision = Column(Integer, default=0)


class Cart(Base):
    __tablename__ = "carts"
    id = key()
    user_id = owner(True)
    items = Column(JSON, default=dict)
    version = Column(Integer, default=0)
    request_budget = Column(Integer)
    restrictions = Column(JSON, default=dict)


class Confirmation(Base):
    __tablename__ = "confirmations"
    id = key()
    user_id = owner()
    cart_id = Column(String, ForeignKey("carts.id"))
    version = Column(Integer)
    snapshot = Column(JSON)
    total = Column(Integer)
    created = Column(Float)
    expires = Column(Float)
    consumed = Column(Boolean, default=False)
    invalidated = Column(Boolean, default=False)


class Order(Base):
    __tablename__ = "orders"
    id = key()
    user_id = owner()
    confirmation_id = Column(String, ForeignKey("confirmations.id"), unique=True)
    summary = Column(JSON)
    address = Column(String)
    created = Column(Float)
    cancelled = Column(Float)
    schedule = Column(JSON)


class Conversation(Base):
    __tablename__ = "conversations"
    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    history = Column(JSON, default=list)
    state = Column(JSON, default=dict)


class Taste(Base):
    __tablename__ = "taste"
    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    settings = Column(JSON, nullable=False, default=dict)
    signals = Column(JSON, nullable=False, default=dict)


class MealPlan(Base):
    __tablename__ = "meal_plans"
    id = key()
    user_id = owner()
    created = Column(Float, index=True, nullable=False)
    version = Column(Integer, nullable=False)
    kind = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
