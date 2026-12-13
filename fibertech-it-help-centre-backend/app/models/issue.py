from datetime import datetime, timezone

from ..extensions import db


class Issue(db.Model):
    __tablename__ = "issues"
    __table_args__ = (
        db.UniqueConstraint("subcategory_id", "slug", name="uq_issues_subcategory_slug"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    is_frontend_visible = db.Column(db.Boolean, nullable=False, default=True)
    subcategory_id = db.Column(db.Integer, db.ForeignKey("subcategories.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    subcategory = db.relationship("Subcategory", back_populates="issues")
    articles = db.relationship("Article", back_populates="issue", lazy=True)

    help_requests = db.relationship(
        "HelpRequest",
        back_populates="issue",
        lazy=True,
    )
