from datetime import datetime, timezone

from sqlalchemy import (
    String, Integer, BigInteger, Boolean, DateTime,
    Date, ForeignKey, Text
)

from sqlalchemy.orm import (
    Mapped, mapped_column, relationship
)

from app.database.connection import Base


def utc_now():
    return datetime.now(timezone.utc)


class Customer(Base):

    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True
    )

    telegram_user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        unique=True,
        nullable=True
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now
    )

    orders = relationship(
        "Order",
        back_populates="customer"
    )

    tickets = relationship(
        "SupportTicket",
        back_populates="customer"
    )

    def __repr__(self):
        return f"Customer({self.customer_id}, {self.name})"


class Order(Base):

    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True
    )

    customer_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("customers.customer_id"),
        nullable=False,
        index=True
    )

    product: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    order_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True
    )

    payment_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    expected_delivery: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    tracking_number: Mapped[str | None] = mapped_column(
        String(100),
        unique=True,
        nullable=True
    )

    refund_status: Mapped[str] = mapped_column(
        String(30),
        default="None",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    customer = relationship(
        "Customer",
        back_populates="orders"
    )

    tickets = relationship(
        "SupportTicket",
        back_populates="order"
    )

    def __repr__(self):
        return f"Order({self.order_id}, {self.status})"


class SupportTicket(Base):

    __tablename__ = "support_tickets"

    ticket_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    customer_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("customers.customer_id"),
        nullable=False,
        index=True
    )

    order_id: Mapped[str | None] = mapped_column(
        String(20),
        ForeignKey("orders.order_id"),
        nullable=True,
        index=True
    )

    category: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    priority: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    sentiment: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    recommended_action: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    escalation: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    ticket_status: Mapped[str] = mapped_column(
        String(30),
        default="Open",
        nullable=False
    )

    resolution: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    customer = relationship(
        "Customer",
        back_populates="tickets"
    )

    order = relationship(
        "Order",
        back_populates="tickets"
    )

    messages = relationship(
        "TicketMessage",
        back_populates="ticket",
        cascade="all, delete-orphan"
    )


class TicketMessage(Base):

    __tablename__ = "ticket_messages"

    message_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    ticket_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("support_tickets.ticket_id"),
        nullable=False,
        index=True
    )

    sender_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    message_text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    ticket = relationship(
        "SupportTicket",
        back_populates="messages"
    )

    def __repr__(self):
        return f"TicketMessage({self.message_id}, {self.sender_type})"


class ToolCallLog(Base):

    __tablename__ = "tool_call_logs"

    log_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    ticket_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("support_tickets.ticket_id"),
        nullable=True
    )

    customer_id: Mapped[str | None] = mapped_column(
        String(20),
        ForeignKey("customers.customer_id"),
        nullable=True
    )

    tool_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    order_id: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    success: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    execution_time_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )
