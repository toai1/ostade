from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class PaymentRequest(Base):
    """A manual payment request for a paid plan.

    Ostade never stores card numbers: the member pays through their bank or
    PayPal, keeps the generated reference, and an administrator confirms the
    payment before the plan is switched on.
    """

    __tablename__ = "payment_requests"

    id = Column(Integer, primary_key=True, index=True)
    reference = Column(String(40), unique=True, index=True, nullable=False)
    user_id = Column(Integer, index=True, nullable=False)
    plan = Column(String(40), nullable=False)
    method = Column(String(30), nullable=False)  # cib | edahabia | paypal
    amount = Column(Integer, nullable=False)
    currency = Column(String(10), default="DZD", server_default="DZD")
    status = Column(String(20), default="pending", server_default="pending", index=True)
    # pending -> submitted -> confirmed | rejected
    # pending/submitted -> cancelled
    transaction_reference = Column(String(200), nullable=True)
    note = Column(Text, nullable=True)
    admin_note = Column(Text, nullable=True)
    confirmed_by = Column(String(100), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    submitted_at = Column(DateTime, nullable=True)
    confirmed_at = Column(DateTime, nullable=True)
