"""Add ticket identifiers, issue links, and ticket status history.

Revision ID: 9b7e1c4d2a11
Revises: 7a6d2c1f8e90
"""
from alembic import op
import sqlalchemy as sa


revision = "9b7e1c4d2a11"
down_revision = "7a6d2c1f8e90"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("help_requests") as batch_op:
        batch_op.add_column(sa.Column("ticket_id", sa.String(length=30), nullable=True))
        batch_op.add_column(sa.Column("issue_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_help_requests_ticket_id", ["ticket_id"], unique=True)
        batch_op.create_index("ix_help_requests_issue_id", ["issue_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_help_requests_issue_id",
            "issues",
            ["issue_id"],
            ["id"],
        )

    # Existing requests receive deterministic, non-repeating ticket identifiers.
    # The current production database may be empty, but this keeps the migration
    # safe for any existing rows.
    bind = op.get_bind()
    bind.execute(sa.text("""
        UPDATE help_requests
        SET ticket_id =
            'FT-' ||
            COALESCE(strftime('%Y', created_at), '0000') ||
            '-' ||
            printf('%06d', id)
        WHERE ticket_id IS NULL
    """))

    with op.batch_alter_table("help_requests") as batch_op:
        batch_op.alter_column("ticket_id", existing_type=sa.String(length=30), nullable=False)

    op.create_table(
        "ticket_status_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("help_request_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("note", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["help_request_id"],
            ["help_requests.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ticket_status_history_help_request_id",
        "ticket_status_history",
        ["help_request_id"],
        unique=False,
    )

    # Backfill the initial state for pre-existing help requests.
    bind.execute(sa.text("""
        INSERT INTO ticket_status_history (help_request_id, status, note, created_at)
        SELECT id, status, 'Initial ticket status', created_at
        FROM help_requests
    """))


def downgrade():
    op.drop_index(
        "ix_ticket_status_history_help_request_id",
        table_name="ticket_status_history",
    )
    op.drop_table("ticket_status_history")

    with op.batch_alter_table("help_requests") as batch_op:
        batch_op.drop_constraint("fk_help_requests_issue_id", type_="foreignkey")
        batch_op.drop_index("ix_help_requests_issue_id")
        batch_op.drop_index("ix_help_requests_ticket_id")
        batch_op.drop_column("issue_id")
        batch_op.drop_column("ticket_id")
