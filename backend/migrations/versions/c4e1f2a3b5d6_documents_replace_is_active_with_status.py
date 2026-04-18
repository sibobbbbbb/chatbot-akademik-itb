"""documents_replace_is_active_with_status

Revision ID: c4e1f2a3b5d6
Revises: e5b8f7d6f4ad
Create Date: 2026-04-15 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = 'c4e1f2a3b5d6'
down_revision: Union[str, Sequence[str], None] = 'e5b8f7d6f4ad'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

documentstatus_enum = sa.Enum(
    'INDEXING', 'ACTIVE', 'PENDING_SUPERSESSION', 'SUPERSEDED', 'FAILED',
    name='documentstatus',
)


def upgrade() -> None:
    # 1. Create the ENUM type in PostgreSQL
    documentstatus_enum.create(op.get_bind(), checkfirst=True)

    # 2. Add status column (nullable first so existing rows don't violate NOT NULL)
    op.add_column(
        'documents',
        sa.Column('status', documentstatus_enum, nullable=True),
    )

    # 3. Migrate data: is_active=True → ACTIVE, is_active=False → SUPERSEDED
    op.execute(
        "UPDATE documents SET status = 'ACTIVE' WHERE is_active = TRUE"
    )
    op.execute(
        "UPDATE documents SET status = 'SUPERSEDED' WHERE is_active = FALSE"
    )

    # 4. Make status NOT NULL now that all rows have a value
    op.alter_column('documents', 'status', nullable=False)

    # 5. Drop the old is_active column
    op.drop_column('documents', 'is_active')

    # 6. Make version nullable
    op.alter_column(
        'documents', 'version',
        existing_type=sqlmodel.sql.sqltypes.AutoString(),
        nullable=True,
    )


def downgrade() -> None:
    # 1. Restore version as NOT NULL (fill NULLs with empty string first)
    op.execute("UPDATE documents SET version = '' WHERE version IS NULL")
    op.alter_column(
        'documents', 'version',
        existing_type=sqlmodel.sql.sqltypes.AutoString(),
        nullable=False,
    )

    # 2. Re-add is_active column (nullable first)
    op.add_column(
        'documents',
        sa.Column('is_active', sa.Boolean(), nullable=True),
    )

    # 3. Migrate data back: ACTIVE → True, everything else → False
    op.execute(
        "UPDATE documents SET is_active = TRUE WHERE status = 'ACTIVE'"
    )
    op.execute(
        "UPDATE documents SET is_active = FALSE WHERE status != 'ACTIVE'"
    )

    # 4. Make is_active NOT NULL
    op.alter_column('documents', 'is_active', nullable=False)

    # 5. Drop status column
    op.drop_column('documents', 'status')

    # 6. Drop the ENUM type
    documentstatus_enum.drop(op.get_bind(), checkfirst=True)
