# backend/models.py
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Enum, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"
    phone = Column(String(32), primary_key=True, index=True)  # phone as primary identifier
    name = Column(String(200), nullable=False)
    password = Column(String(256), nullable=False)  # hashed password recommended
    created_at = Column(DateTime, default=datetime.utcnow)

    finance = relationship("FinanceSummary", back_populates="user", uselist=False, cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")


class FinanceSummary(Base):
    __tablename__ = "finance_summaries"
    id = Column(Integer, primary_key=True)
    user_phone = Column(String(32), ForeignKey("users.phone", ondelete="CASCADE"), unique=True, nullable=False)
    bank_balance = Column(Float, default=0.0)
    mutual_funds = Column(Float, default=0.0)
    stocks = Column(Float, default=0.0)
    loan = Column(Float, default=0.0)
    credit_score = Column(Integer, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="finance")


class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_phone = Column(String(32), ForeignKey("users.phone", ondelete="CASCADE"), index=True, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(8), default="INR")
    category = Column(String(100))
    merchant = Column(String(200))
    txn_type = Column(String(16))  # debit / credit
    description = Column(Text)
    ts = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="transactions")

# composite index to accelerate queries by user and timestamp
Index("idx_tx_user_ts", Transaction.user_phone, Transaction.ts)
