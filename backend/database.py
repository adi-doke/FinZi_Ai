# backend/database.py
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session, declarative_base

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./backend/data/dev_transactions.db")

# SQLAlchemy engine
# echo=True for debugging SQL queries (set to False in production)
engine = create_engine(DATABASE_URL, echo=False, future=True)

# Use scoped_session to be safe with threaded servers
SessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False))

Base = declarative_base()

def get_db():
    """
    Use this generator in route functions when needed.
    Example:
        db = next(get_db())
        ... use db ...
        db.close()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
