"""Practice-management models: the operating-system layer.

These tables turn Ostade from a professional feed into a system of record for a
lawyer or a firm. A ``Matter`` is the anchor: schedule events, documents,
notes, invoices, signatures and client requests all point at it.

Everything is additive. Older databases keep working because SQLAlchemy creates
the new tables on startup and the only column added to an existing table is
``case_events.matter_id`` (handled in ``core.database``).
"""
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from app.core.database import Base


class Firm(Base):
    """A law firm / cabinet. One owner, many seats."""

    __tablename__ = "firms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    city = Column(String(120))
    address = Column(String(300))
    phone = Column(String(60))
    email = Column(String(255))
    website = Column(String(300))
    bar_association = Column(String(150))
    invite_code = Column(String(24), unique=True, index=True, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class FirmMember(Base):
    __tablename__ = "firm_members"
    __table_args__ = (UniqueConstraint("firm_id", "user_id", name="uq_firm_member"),)

    id = Column(Integer, primary_key=True, index=True)
    firm_id = Column(Integer, ForeignKey("firms.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=True)
    invited_email = Column(String(255), index=True, nullable=True)
    role = Column(String(30), default="lawyer")  # owner | admin | lawyer | paralegal | assistant
    title = Column(String(120))
    status = Column(String(20), default="active", index=True)  # active | invited | removed
    created_at = Column(DateTime, server_default=func.now())


class Matter(Base):
    """A case / file. The unit every other practice object hangs from."""

    __tablename__ = "matters"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    firm_id = Column(Integer, ForeignKey("firms.id"), index=True, nullable=True)
    client_user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=True)

    title = Column(String(240), nullable=False)
    reference = Column(String(60), index=True)
    category = Column(String(40), default="other", index=True)
    status = Column(String(30), default="active", index=True)
    priority = Column(String(20), default="normal")

    client_name = Column(String(200))
    client_email = Column(String(255))
    client_phone = Column(String(60))
    client_company = Column(String(200))

    opposing_party = Column(String(240))
    opposing_counsel = Column(String(240))
    court = Column(String(200))
    case_number = Column(String(120))
    description = Column(Text)

    fee_type = Column(String(20), default="fixed")  # fixed | hourly | retainer | contingency
    fee_amount = Column(Float, default=0)
    currency = Column(String(10), default="DZD", server_default="DZD")

    portal_token = Column(String(64), unique=True, index=True, nullable=True)
    portal_enabled = Column(Boolean, default=False)

    opened_at = Column(DateTime, server_default=func.now())
    closed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class MatterDocument(Base):
    __tablename__ = "matter_documents"

    id = Column(Integer, primary_key=True, index=True)
    matter_id = Column(Integer, ForeignKey("matters.id"), index=True, nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    filename = Column(String(500), nullable=False)
    stored_path = Column(String(1000), nullable=False)
    mime = Column(String(120), default="application/octet-stream")
    size = Column(Integer, default=0)
    kind = Column(String(40), default="other")  # pleading | evidence | contract | correspondence | court | invoice | other
    note = Column(String(500))
    visible_to_client = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())


class MatterActivity(Base):
    """Human-readable timeline entry. Written automatically by the API."""

    __tablename__ = "matter_activities"

    id = Column(Integer, primary_key=True, index=True)
    matter_id = Column(Integer, ForeignKey("matters.id"), index=True, nullable=False)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    actor_name = Column(String(200))
    kind = Column(String(40), default="note", index=True)
    title = Column(String(300), nullable=False)
    body = Column(Text)
    created_at = Column(DateTime, server_default=func.now())


class ClientIntake(Base):
    """A prospective client's request, submitted through a public link."""

    __tablename__ = "client_intakes"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(64), unique=True, index=True, nullable=False)
    lawyer_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    firm_id = Column(Integer, ForeignKey("firms.id"), nullable=True)

    name = Column(String(200), nullable=False)
    email = Column(String(255))
    phone = Column(String(60))
    company = Column(String(200))
    category = Column(String(40), default="other")
    subject = Column(String(240), nullable=False)
    description = Column(Text)
    urgency = Column(String(20), default="normal")
    preferred_contact = Column(String(20), default="email")

    status = Column(String(20), default="new", index=True)  # new | reviewing | accepted | declined | converted
    matter_id = Column(Integer, ForeignKey("matters.id"), nullable=True)
    lawyer_note = Column(Text)
    source = Column(String(40), default="link")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(String(40), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    matter_id = Column(Integer, ForeignKey("matters.id"), index=True, nullable=True)
    client_name = Column(String(200))
    client_email = Column(String(255))
    client_address = Column(String(300))

    currency = Column(String(10), default="DZD", server_default="DZD")
    items = Column(JSON, default=list)
    subtotal = Column(Float, default=0)
    tax_rate = Column(Float, default=0)
    total = Column(Float, default=0)

    status = Column(String(20), default="draft", index=True)  # draft | sent | paid | overdue | void
    notes = Column(Text)
    issued_at = Column(DateTime, server_default=func.now())
    due_at = Column(DateTime, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    payment_method = Column(String(30), nullable=True)
    payment_reference = Column(String(120), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class SignatureRequest(Base):
    """Simple electronic signature with a tamper-evident audit trail.

    This is deliberately not a qualified signature: it records who signed,
    when, from which address, and the SHA-256 of the signed content so any later
    change is detectable. A qualified provider can be plugged in later without
    changing the rest of the product.
    """

    __tablename__ = "signature_requests"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    matter_id = Column(Integer, ForeignKey("matters.id"), index=True, nullable=True)
    document_id = Column(Integer, ForeignKey("matter_documents.id"), nullable=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)

    title = Column(String(240), nullable=False)
    body = Column(Text)
    signer_name = Column(String(200), nullable=False)
    signer_email = Column(String(255))
    status = Column(String(20), default="pending", index=True)  # pending | signed | declined | cancelled | expired

    content_hash = Column(String(64))
    signature_data = Column(Text)  # PNG data URL drawn on the canvas
    signed_name = Column(String(200))
    signed_at = Column(DateTime, nullable=True)
    signer_ip = Column(String(80))
    signer_agent = Column(String(400))
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class AuditLog(Base):
    """Who did what, to which object, and when. Required for firm buyers."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=True)
    actor_email = Column(String(255))
    action = Column(String(80), index=True, nullable=False)
    entity = Column(String(60), index=True)
    entity_id = Column(Integer, index=True, nullable=True)
    detail = Column(JSON)
    ip = Column(String(80))
    created_at = Column(DateTime, server_default=func.now(), index=True)


class LawyerReview(Base):
    """A review of a lawyer. ``is_verified`` means the author had a real matter."""

    __tablename__ = "lawyer_reviews"

    id = Column(Integer, primary_key=True, index=True)
    lawyer_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    matter_id = Column(Integer, ForeignKey("matters.id"), nullable=True)
    rating = Column(Integer, nullable=False)
    body = Column(Text)
    is_verified = Column(Boolean, default=False)
    reply = Column(Text)
    created_at = Column(DateTime, server_default=func.now())


class BarVerification(Base):
    """Proof of bar membership, reviewed by an administrator."""

    __tablename__ = "bar_verifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    bar_number = Column(String(100))
    bar_association = Column(String(150))
    card_path = Column(String(1000))
    status = Column(String(20), default="pending", index=True)  # pending | approved | rejected
    note = Column(String(500))
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class NotificationOutbox(Base):
    """Every outbound message is recorded, whether or not a provider is set.

    Email uses SMTP when configured. WhatsApp uses the Cloud API when a token
    and phone-number id are present. Otherwise the row stays ``queued`` with a
    clear reason, so nothing is silently lost and the UI can show the intent.
    """

    __tablename__ = "notification_outbox"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=True)
    channel = Column(String(20), default="email", index=True)  # email | whatsapp | sms | inapp
    recipient = Column(String(255))
    subject = Column(String(300))
    body = Column(Text)
    status = Column(String(20), default="queued", index=True)  # queued | sent | failed | skipped
    provider = Column(String(40))
    error = Column(String(500))
    entity = Column(String(60))
    entity_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), index=True)
    sent_at = Column(DateTime, nullable=True)
