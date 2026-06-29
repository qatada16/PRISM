"""SQLAlchemy table definitions and engine/session setup."""
from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from backend import config

engine = create_engine(
    config.DB_URL,
    connect_args={"check_same_thread": False} if config.DB_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Setting(Base):
    """Key/value store for all admin-configurable settings."""

    __tablename__ = "settings"

    key = Column(String, primary_key=True, index=True)
    value = Column(Text, nullable=False, default="")


class ApiKey(Base):
    """One encrypted API key per provider."""

    __tablename__ = "api_keys"

    provider = Column(String, primary_key=True, index=True)
    encrypted_key = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Message(Base):
    """A processed customer message and its analysis result."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    content = Column(Text, nullable=False)
    category = Column(String, index=True)
    sentiment = Column(String, index=True)
    reply = Column(Text)
    model_used = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


def init_db() -> None:
    """Create all tables. Safe to call repeatedly."""
    Base.metadata.create_all(bind=engine)
