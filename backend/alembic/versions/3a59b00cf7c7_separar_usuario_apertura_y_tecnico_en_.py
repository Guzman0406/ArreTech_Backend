"""separar usuario_apertura y tecnico en tickets

Revision ID: 3a59b00cf7c7
Revises: 94a743e2debe
Create Date: 2026-12-01 23:31:28.540085

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3a59b00cf7c7'
down_revision = '94a743e2debe'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column('tickets_servicio', 'id_usuario', new_column_name='id_usuario_apertura')
    op.add_column('tickets_servicio', sa.Column('id_tecnico', sa.Integer(), nullable=True))
    op.drop_constraint('tickets_servicio_id_usuario_fkey', 'tickets_servicio', type_='foreignkey')
    op.create_foreign_key(
        'tickets_servicio_id_usuario_apertura_fkey',
        'tickets_servicio', 'usuarios', ['id_usuario_apertura'], ['id'],
    )
    op.create_foreign_key(
        'tickets_servicio_id_tecnico_fkey',
        'tickets_servicio', 'usuarios', ['id_tecnico'], ['id'],
    )


def downgrade() -> None:
    op.drop_constraint('tickets_servicio_id_tecnico_fkey', 'tickets_servicio', type_='foreignkey')
    op.drop_column('tickets_servicio', 'id_tecnico')
    op.drop_constraint('tickets_servicio_id_usuario_apertura_fkey', 'tickets_servicio', type_='foreignkey')
    op.alter_column('tickets_servicio', 'id_usuario_apertura', new_column_name='id_usuario')
    op.create_foreign_key(
        'tickets_servicio_id_usuario_fkey',
        'tickets_servicio', 'usuarios', ['id_usuario'], ['id'],
    )