from datetime import datetime, timezone

from ..extensions import db

class HelpRequest(db.Model):
    __tablename__ = "help_requests"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    ticket_id = db.Column(
        db.String(30),
        nullable=False,
        unique=True,
        index=True,
    )

    issue_id = db.Column(
        db.Integer,
        db.ForeignKey("issues.id"),
        nullable=True,
        index=True,
    )

    name = db.Column(
        db.String(100),
        nullable=False,
    )

    email = db.Column(
        db.String(255),
        nullable=False,
    )

    subject = db.Column(
        db.String(200),
        nullable=False,
    )

    description = db.Column(
        db.Text,
        nullable=False,
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="OPEN",
        index=True,

    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    status_history = db.relationship(
        "TicketStatusHistory",
        back_populates="help_request",
        cascade="all, delete-orphan",
        order_by="TicketStatusHistory.created_at.asc()",
    )

    issue = db.relationship(
        "Issue",
        back_populates="help_requests",
    )