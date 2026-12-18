import os

# Tests use in-memory SQLite; production remains PostgreSQL via DATABASE_URL.
os.environ.setdefault('DATABASE_URL', 'sqlite://')

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.accounts import User, Wallet, LedgerEntry, WalletHold
from app.payment_processing.models import Payment, CallbackReceipt
from app.notifications.models import Notification


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()
