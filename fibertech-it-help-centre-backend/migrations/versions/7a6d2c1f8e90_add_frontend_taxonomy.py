"""Add frontend taxonomy and connect articles to issues.

Revision ID: 7a6d2c1f8e90
Revises: 4c9a1c3a459b
"""
from alembic import op
import sqlalchemy as sa

revision = "7a6d2c1f8e90"
down_revision = "4c9a1c3a459b"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "subcategories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("is_frontend_visible", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("category_id", "slug", name="uq_subcategories_category_slug"),
    )
    op.create_index("ix_subcategories_category_id", "subcategories", ["category_id"])

    op.create_table(
        "issues",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("slug", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("is_frontend_visible", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("subcategory_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["subcategory_id"], ["subcategories.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("subcategory_id", "slug", name="uq_issues_subcategory_slug"),
    )
    op.create_index("ix_issues_subcategory_id", "issues", ["subcategory_id"])

    with op.batch_alter_table("articles") as batch_op:
        batch_op.add_column(sa.Column("issue_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_articles_issue_id", ["issue_id"], unique=False)
        batch_op.create_foreign_key("fk_articles_issue_id", "issues", ["issue_id"], ["id"])


def downgrade():
    with op.batch_alter_table("articles") as batch_op:
        batch_op.drop_constraint("fk_articles_issue_id", type_="foreignkey")
        batch_op.drop_index("ix_articles_issue_id")
        batch_op.drop_column("issue_id")
    op.drop_index("ix_issues_subcategory_id", table_name="issues")
    op.drop_table("issues")
    op.drop_index("ix_subcategories_category_id", table_name="subcategories")
    op.drop_table("subcategories")
