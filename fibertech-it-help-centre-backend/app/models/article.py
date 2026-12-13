from datetime import datetime, timezone

from ..extensions import db
from .article_tag import article_tags


class Article(db.Model):
    __tablename__ = "articles"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True,
    )

    slug = db.Column(
        db.String(150),
        nullable=False,
        unique=True,
    )

    title = db.Column(
        db.String(200),
        nullable=False,
    )

    summary = db.Column(
        db.Text,
        nullable=False,
    )

    body = db.Column(
        db.Text,
        nullable=False,
    )

    issue_id = db.Column(
        db.Integer,
        db.ForeignKey("issues.id"),
        nullable=False,
        index=True,
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id"),
        nullable=False,
        index=True,

    )

    last_updated = db.Column(
        db.Date,
        nullable=False,
    )

    is_published = db.Column(
        db.Boolean,
        nullable=False,
        default=True,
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

    issue = db.relationship(
        "Issue",
        back_populates="articles",
    )

    category = db.relationship(
        "Category",
        back_populates="articles",
    )

    tags = db.relationship(
        "Tag",
        secondary=article_tags,
        back_populates="articles",
    )