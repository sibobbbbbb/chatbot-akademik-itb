"""add_chat_message_sources

Revision ID: d7e2f3a4b6c5
Revises: c4e1f2a3b5d6
Create Date: 2026-04-16 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = 'd7e2f3a4b6c5'
down_revision: Union[str, Sequence[str], None] = 'c4e1f2a3b5d6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'chat_message_sources',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('message_id', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('document_id', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column('document_name', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('document_version', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column('chunk_index', sa.Integer(), nullable=True),
        sa.Column('snippet', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('similarity_score', sa.Float(), nullable=False),
        sa.Column('retrieved_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['message_id'], ['chat_messages.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('chat_message_sources')
