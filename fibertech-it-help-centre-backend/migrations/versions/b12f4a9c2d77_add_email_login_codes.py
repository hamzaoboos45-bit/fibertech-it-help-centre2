"""Create email login-code storage for customer verification."""
from alembic import op
import sqlalchemy as sa
revision = 'b12f4a9c2d77'
down_revision = '9b7e1c4d2a11'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('email_login_codes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('code_hash', sa.String(length=128), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_email_login_codes_email', 'email_login_codes', ['email'], unique=False)

def downgrade():
    op.drop_index('ix_email_login_codes_email', table_name='email_login_codes')
    op.drop_table('email_login_codes')
