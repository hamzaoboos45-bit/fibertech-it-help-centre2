from datetime import datetime, timezone

from ..extensions import db


class TicketStatusHistory(db.Model):
    __tablename__ = "ticket_status_history"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    help_request_id = db.Column(
        db.Integer,
        db.ForeignKey("help_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    status = db.Column(
        db.String(20),
        nullable=False,
    )

    note = db.Column(
        db.String(255),
        nullable=False,
        default="",
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    help_request = db.relationship(
        "HelpRequest",
        back_populates="status_history",
    )
