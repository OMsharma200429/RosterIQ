"""initial schema

Revision ID: 0001
Revises: 
Create Date: 2026-11-29 13:26:38.211949
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Reviewed and adjusted by hand (see the pods/employees circular FK note).
    op.create_table('pods',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('lead_employee_id', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pods')),
    sa.UniqueConstraint('name', name=op.f('uq_pods_name'))
    )
    op.create_table('processes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('status', sa.Enum('ACTIVE', 'INACTIVE', name='entity_status', native_enum=False, create_constraint=True, length=30), server_default='ACTIVE', nullable=False),
    sa.Column('default_min_staff', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('default_operating_weekdays', postgresql.ARRAY(sa.SmallInteger()), server_default=sa.text("'{0,1,2,3,4,5,6}'::smallint[]"), nullable=False),
    sa.Column('default_operates_on_public_holidays', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('cardinality(default_operating_weekdays) >= 1', name=op.f('ck_processes_default_weekdays_not_empty')),
    sa.CheckConstraint('default_min_staff >= 0', name=op.f('ck_processes_default_min_staff_non_negative')),
    sa.CheckConstraint('default_operating_weekdays <@ ARRAY[0,1,2,3,4,5,6]::smallint[]', name=op.f('ck_processes_default_weekdays_valid')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_processes')),
    sa.UniqueConstraint('code', name=op.f('uq_processes_code')),
    sa.UniqueConstraint('name', name=op.f('uq_processes_name'))
    )
    op.create_table('system_settings',
    sa.Column('key', sa.String(length=100), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_system_settings'))
    )
    op.create_table('brands',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('status', sa.Enum('ACTIVE', 'INACTIVE', name='entity_status', native_enum=False, create_constraint=True, length=30), server_default='ACTIVE', nullable=False),
    sa.Column('pod_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['pod_id'], ['pods.id'], name=op.f('fk_brands_pod_id_pods'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_brands')),
    sa.UniqueConstraint('code', name=op.f('uq_brands_code')),
    sa.UniqueConstraint('name', name=op.f('uq_brands_name'))
    )
    op.create_index(op.f('ix_brands_pod_id'), 'brands', ['pod_id'], unique=False)
    op.create_table('employees',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('employee_code', sa.String(length=20), nullable=False),
    sa.Column('full_name', sa.String(length=120), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('phone', sa.String(length=30), nullable=True),
    sa.Column('designation', sa.String(length=80), nullable=False),
    sa.Column('pod_id', sa.Integer(), nullable=False),
    sa.Column('employment_status', sa.Enum('ACTIVE', 'INACTIVE', name='employment_status', native_enum=False, create_constraint=True, length=30), server_default='ACTIVE', nullable=False),
    sa.Column('joining_date', sa.Date(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['pod_id'], ['pods.id'], name=op.f('fk_employees_pod_id_pods'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_employees')),
    sa.UniqueConstraint('email', name=op.f('uq_employees_email')),
    sa.UniqueConstraint('employee_code', name=op.f('uq_employees_employee_code'))
    )
    op.create_index(op.f('ix_employees_pod_id'), 'employees', ['pod_id'], unique=False)
    # pods <-> employees is a circular reference: pods.lead_employee_id is added here,
    # after both tables exist. (Alembic silently drops use_alter FKs inside create_table.)
    op.create_foreign_key(
        op.f('fk_pods_lead_employee_id_employees'), 'pods', 'employees',
        ['lead_employee_id'], ['id'], ondelete='SET NULL',
    )
    op.create_table('brand_processes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('brand_id', sa.Integer(), nullable=False),
    sa.Column('process_id', sa.Integer(), nullable=False),
    sa.Column('operating_weekdays', postgresql.ARRAY(sa.SmallInteger()), nullable=False),
    sa.Column('operates_on_public_holidays', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('min_staff', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('shift_start', sa.Time(), nullable=True),
    sa.Column('shift_end', sa.Time(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('(shift_start IS NULL) = (shift_end IS NULL)', name=op.f('ck_brand_processes_shift_both_or_neither')),
    sa.CheckConstraint('cardinality(operating_weekdays) >= 1', name=op.f('ck_brand_processes_weekdays_not_empty')),
    sa.CheckConstraint('min_staff >= 0', name=op.f('ck_brand_processes_min_staff_non_negative')),
    sa.CheckConstraint('operating_weekdays <@ ARRAY[0,1,2,3,4,5,6]::smallint[]', name=op.f('ck_brand_processes_weekdays_valid')),
    sa.CheckConstraint('shift_start IS NULL OR shift_start < shift_end', name=op.f('ck_brand_processes_shift_order')),
    sa.ForeignKeyConstraint(['brand_id'], ['brands.id'], name=op.f('fk_brand_processes_brand_id_brands'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['process_id'], ['processes.id'], name=op.f('fk_brand_processes_process_id_processes'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_brand_processes')),
    sa.UniqueConstraint('brand_id', 'process_id', name='uq_brand_processes_brand_process')
    )
    op.create_index(op.f('ix_brand_processes_brand_id'), 'brand_processes', ['brand_id'], unique=False)
    op.create_index(op.f('ix_brand_processes_process_id'), 'brand_processes', ['process_id'], unique=False)
    op.create_table('employee_availability',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('employee_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Enum('WEEKLY_OFF', 'UNAVAILABLE', name='availability_kind', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('weekday', sa.SmallInteger(), nullable=True),
    sa.Column('start_date', sa.Date(), nullable=True),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('is_mandatory', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(kind = 'WEEKLY_OFF' AND weekday IS NOT NULL) OR (kind = 'UNAVAILABLE' AND weekday IS NULL AND start_date IS NOT NULL AND end_date IS NOT NULL)", name=op.f('ck_employee_availability_kind_fields_valid')),
    sa.CheckConstraint('start_date IS NULL OR end_date IS NULL OR end_date >= start_date', name=op.f('ck_employee_availability_date_order')),
    sa.CheckConstraint('weekday BETWEEN 0 AND 6', name=op.f('ck_employee_availability_weekday_range')),
    sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], name=op.f('fk_employee_availability_employee_id_employees'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_employee_availability'))
    )
    op.create_index(op.f('ix_employee_availability_employee_id'), 'employee_availability', ['employee_id'], unique=False)
    op.create_index('uq_employee_availability_permanent_weekly_off', 'employee_availability', ['employee_id', 'weekday'], unique=True, postgresql_where=sa.text("kind = 'WEEKLY_OFF' AND start_date IS NULL AND end_date IS NULL"))
    op.create_table('public_holidays',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('holiday_date', sa.Date(), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('brand_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['brand_id'], ['brands.id'], name=op.f('fk_public_holidays_brand_id_brands'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_public_holidays'))
    )
    op.create_index('uq_public_holidays_brand_date', 'public_holidays', ['brand_id', 'holiday_date'], unique=True, postgresql_where=sa.text('brand_id IS NOT NULL'))
    op.create_index('uq_public_holidays_company_date', 'public_holidays', ['holiday_date'], unique=True, postgresql_where=sa.text('brand_id IS NULL'))
    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('full_name', sa.String(length=120), nullable=False),
    sa.Column('role', sa.Enum('OPS_MANAGER', 'POD_LEAD', 'EMPLOYEE', name='user_role', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('employee_id', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("role = 'OPS_MANAGER' OR employee_id IS NOT NULL", name=op.f('ck_users_non_manager_has_employee')),
    sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], name=op.f('fk_users_employee_id_employees'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email')),
    sa.UniqueConstraint('employee_id', name=op.f('uq_users_employee_id'))
    )
    op.create_table('audit_logs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('actor_id', sa.Integer(), nullable=True),
    sa.Column('action', sa.String(length=80), nullable=False),
    sa.Column('entity_type', sa.String(length=60), nullable=False),
    sa.Column('entity_id', sa.Integer(), nullable=True),
    sa.Column('before', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('after', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], name=op.f('fk_audit_logs_actor_id_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_logs'))
    )
    op.create_index('ix_audit_logs_created_at', 'audit_logs', ['created_at'], unique=False)
    op.create_index('ix_audit_logs_entity', 'audit_logs', ['entity_type', 'entity_id'], unique=False)
    op.create_table('coverage_rules',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('brand_process_id', sa.Integer(), nullable=False),
    sa.Column('weekday', sa.SmallInteger(), nullable=True),
    sa.Column('specific_date', sa.Date(), nullable=True),
    sa.Column('min_staff', sa.Integer(), nullable=False),
    sa.Column('is_mandatory', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('(weekday IS NOT NULL) <> (specific_date IS NOT NULL)', name=op.f('ck_coverage_rules_exactly_one_selector')),
    sa.CheckConstraint('min_staff >= 0', name=op.f('ck_coverage_rules_min_staff_non_negative')),
    sa.CheckConstraint('weekday BETWEEN 0 AND 6', name=op.f('ck_coverage_rules_weekday_range')),
    sa.ForeignKeyConstraint(['brand_process_id'], ['brand_processes.id'], name=op.f('fk_coverage_rules_brand_process_id_brand_processes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_coverage_rules'))
    )
    op.create_index('uq_coverage_rules_bp_date', 'coverage_rules', ['brand_process_id', 'specific_date'], unique=True, postgresql_where=sa.text('specific_date IS NOT NULL'))
    op.create_index('uq_coverage_rules_bp_weekday', 'coverage_rules', ['brand_process_id', 'weekday'], unique=True, postgresql_where=sa.text('weekday IS NOT NULL'))
    op.create_table('employee_assignments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('employee_id', sa.Integer(), nullable=False),
    sa.Column('brand_process_id', sa.Integer(), nullable=False),
    sa.Column('role', sa.Enum('PRIMARY', 'BACKUP', name='assignment_role', native_enum=False, create_constraint=True, length=30), server_default='PRIMARY', nullable=False),
    sa.Column('priority', sa.Integer(), server_default=sa.text('100'), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['brand_process_id'], ['brand_processes.id'], name=op.f('fk_employee_assignments_brand_process_id_brand_processes'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], name=op.f('fk_employee_assignments_employee_id_employees'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_employee_assignments')),
    sa.UniqueConstraint('employee_id', 'brand_process_id', name='uq_employee_assignments_employee_brand_process')
    )
    op.create_index(op.f('ix_employee_assignments_brand_process_id'), 'employee_assignments', ['brand_process_id'], unique=False)
    op.create_table('leave_requests',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('employee_id', sa.Integer(), nullable=False),
    sa.Column('type', sa.Enum('LEAVE', 'COMP_OFF', name='leave_type', native_enum=False, create_constraint=True, length=30), server_default='LEAVE', nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=False),
    sa.Column('status', sa.Enum('PENDING', 'APPROVED', 'REJECTED', name='leave_status', native_enum=False, create_constraint=True, length=30), server_default='PENDING', nullable=False),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('decided_by_id', sa.Integer(), nullable=True),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('decision_note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(status = 'PENDING' AND decided_at IS NULL) OR (status <> 'PENDING' AND decided_at IS NOT NULL)", name=op.f('ck_leave_requests_decision_consistent')),
    sa.CheckConstraint('end_date >= start_date', name=op.f('ck_leave_requests_date_order')),
    sa.ForeignKeyConstraint(['decided_by_id'], ['users.id'], name=op.f('fk_leave_requests_decided_by_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], name=op.f('fk_leave_requests_employee_id_employees'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_leave_requests'))
    )
    op.create_index('ix_leave_requests_employee_dates', 'leave_requests', ['employee_id', 'start_date', 'end_date'], unique=False)
    op.create_index('ix_leave_requests_status', 'leave_requests', ['status'], unique=False)
    op.create_table('rosters',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('year', sa.SmallInteger(), nullable=False),
    sa.Column('month', sa.SmallInteger(), nullable=False),
    sa.Column('status', sa.Enum('DRAFT', 'PUBLISHED', name='roster_status', native_enum=False, create_constraint=True, length=30), server_default='DRAFT', nullable=False),
    sa.Column('version', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('generated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('generated_by_id', sa.Integer(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('published_by_id', sa.Integer(), nullable=True),
    sa.Column('settings_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(status = 'PUBLISHED') = (published_at IS NOT NULL)", name=op.f('ck_rosters_published_has_timestamp')),
    sa.CheckConstraint('month BETWEEN 1 AND 12', name=op.f('ck_rosters_month_range')),
    sa.CheckConstraint('year BETWEEN 2000 AND 2100', name=op.f('ck_rosters_year_range')),
    sa.ForeignKeyConstraint(['generated_by_id'], ['users.id'], name=op.f('fk_rosters_generated_by_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['published_by_id'], ['users.id'], name=op.f('fk_rosters_published_by_id_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rosters')),
    sa.UniqueConstraint('year', 'month', name='uq_rosters_year_month')
    )
    op.create_table('conflicts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('roster_id', sa.Integer(), nullable=False),
    sa.Column('conflict_date', sa.Date(), nullable=False),
    sa.Column('brand_process_id', sa.Integer(), nullable=True),
    sa.Column('employee_id', sa.Integer(), nullable=True),
    sa.Column('type', sa.Enum('COVERAGE_GAP', 'INSUFFICIENT_STAFFING', 'EMPLOYEE_UNAVAILABLE', 'OVERLAPPING_ASSIGNMENT', 'WEEKLY_OFF_CONFLICT', 'RULE_VIOLATION', name='conflict_type', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('severity', sa.Enum('CRITICAL', 'WARNING', 'INFO', name='conflict_severity', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('is_mandatory', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('message', sa.Text(), nullable=False),
    sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('suggested_actions', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('status', sa.Enum('OPEN', 'ACKNOWLEDGED', 'RESOLVED', name='conflict_status', native_enum=False, create_constraint=True, length=30), server_default='OPEN', nullable=False),
    sa.Column('ack_reason', sa.Text(), nullable=True),
    sa.Column('acknowledged_by_id', sa.Integer(), nullable=True),
    sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('fingerprint', sa.String(length=200), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("is_mandatory OR severity <> 'CRITICAL'", name=op.f('ck_conflicts_critical_requires_mandatory')),
    sa.CheckConstraint("status <> 'ACKNOWLEDGED' OR (ack_reason IS NOT NULL AND length(btrim(ack_reason)) > 0)", name=op.f('ck_conflicts_ack_requires_reason')),
    sa.ForeignKeyConstraint(['acknowledged_by_id'], ['users.id'], name=op.f('fk_conflicts_acknowledged_by_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['brand_process_id'], ['brand_processes.id'], name=op.f('fk_conflicts_brand_process_id_brand_processes'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], name=op.f('fk_conflicts_employee_id_employees'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['roster_id'], ['rosters.id'], name=op.f('fk_conflicts_roster_id_rosters'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_conflicts')),
    sa.UniqueConstraint('roster_id', 'fingerprint', name='uq_conflicts_roster_fingerprint')
    )
    op.create_index(op.f('ix_conflicts_brand_process_id'), 'conflicts', ['brand_process_id'], unique=False)
    op.create_index(op.f('ix_conflicts_employee_id'), 'conflicts', ['employee_id'], unique=False)
    op.create_index('ix_conflicts_roster_date', 'conflicts', ['roster_id', 'conflict_date'], unique=False)
    op.create_index('ix_conflicts_roster_status', 'conflicts', ['roster_id', 'status'], unique=False)
    op.create_table('roster_entries',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('roster_id', sa.Integer(), nullable=False),
    sa.Column('employee_id', sa.Integer(), nullable=False),
    sa.Column('entry_date', sa.Date(), nullable=False),
    sa.Column('day_status', sa.Enum('WORKING', 'WEEKLY_OFF', 'LEAVE', 'COMP_OFF', 'HOLIDAY', 'UNAVAILABLE', 'NOT_REQUIRED', name='day_status', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('source', sa.Enum('AUTO', 'MANUAL', name='entry_source', native_enum=False, create_constraint=True, length=30), server_default='AUTO', nullable=False),
    sa.Column('is_locked', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], name=op.f('fk_roster_entries_employee_id_employees'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['roster_id'], ['rosters.id'], name=op.f('fk_roster_entries_roster_id_rosters'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roster_entries')),
    sa.UniqueConstraint('roster_id', 'employee_id', 'entry_date', name='uq_roster_entries_roster_employee_date')
    )
    op.create_index(op.f('ix_roster_entries_employee_id'), 'roster_entries', ['employee_id'], unique=False)
    op.create_index('ix_roster_entries_roster_date', 'roster_entries', ['roster_id', 'entry_date'], unique=False)
    op.create_table('roster_assignments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('entry_id', sa.Integer(), nullable=False),
    sa.Column('brand_process_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.Enum('PRIMARY', 'BACKUP_FILL', name='assignment_kind', native_enum=False, create_constraint=True, length=30), server_default='PRIMARY', nullable=False),
    sa.Column('shift_start', sa.Time(), nullable=True),
    sa.Column('shift_end', sa.Time(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('(shift_start IS NULL) = (shift_end IS NULL)', name=op.f('ck_roster_assignments_shift_both_or_neither')),
    sa.CheckConstraint('shift_start IS NULL OR shift_start < shift_end', name=op.f('ck_roster_assignments_shift_order')),
    sa.ForeignKeyConstraint(['brand_process_id'], ['brand_processes.id'], name=op.f('fk_roster_assignments_brand_process_id_brand_processes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['entry_id'], ['roster_entries.id'], name=op.f('fk_roster_assignments_entry_id_roster_entries'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roster_assignments')),
    sa.UniqueConstraint('entry_id', 'brand_process_id', name='uq_roster_assignments_entry_brand_process')
    )
    op.create_index(op.f('ix_roster_assignments_brand_process_id'), 'roster_assignments', ['brand_process_id'], unique=False)
    # ### end Alembic commands ###


def downgrade() -> None:
    # Reviewed and adjusted by hand (see the pods/employees circular FK note).
    op.drop_constraint(op.f('fk_pods_lead_employee_id_employees'), 'pods', type_='foreignkey')
    op.drop_index(op.f('ix_roster_assignments_brand_process_id'), table_name='roster_assignments')
    op.drop_table('roster_assignments')
    op.drop_index('ix_roster_entries_roster_date', table_name='roster_entries')
    op.drop_index(op.f('ix_roster_entries_employee_id'), table_name='roster_entries')
    op.drop_table('roster_entries')
    op.drop_index('ix_conflicts_roster_status', table_name='conflicts')
    op.drop_index('ix_conflicts_roster_date', table_name='conflicts')
    op.drop_index(op.f('ix_conflicts_employee_id'), table_name='conflicts')
    op.drop_index(op.f('ix_conflicts_brand_process_id'), table_name='conflicts')
    op.drop_table('conflicts')
    op.drop_table('rosters')
    op.drop_index('ix_leave_requests_status', table_name='leave_requests')
    op.drop_index('ix_leave_requests_employee_dates', table_name='leave_requests')
    op.drop_table('leave_requests')
    op.drop_index(op.f('ix_employee_assignments_brand_process_id'), table_name='employee_assignments')
    op.drop_table('employee_assignments')
    op.drop_index('uq_coverage_rules_bp_weekday', table_name='coverage_rules', postgresql_where=sa.text('weekday IS NOT NULL'))
    op.drop_index('uq_coverage_rules_bp_date', table_name='coverage_rules', postgresql_where=sa.text('specific_date IS NOT NULL'))
    op.drop_table('coverage_rules')
    op.drop_index('ix_audit_logs_entity', table_name='audit_logs')
    op.drop_index('ix_audit_logs_created_at', table_name='audit_logs')
    op.drop_table('audit_logs')
    op.drop_table('users')
    op.drop_index('uq_public_holidays_company_date', table_name='public_holidays', postgresql_where=sa.text('brand_id IS NULL'))
    op.drop_index('uq_public_holidays_brand_date', table_name='public_holidays', postgresql_where=sa.text('brand_id IS NOT NULL'))
    op.drop_table('public_holidays')
    op.drop_index('uq_employee_availability_permanent_weekly_off', table_name='employee_availability', postgresql_where=sa.text("kind = 'WEEKLY_OFF' AND start_date IS NULL AND end_date IS NULL"))
    op.drop_index(op.f('ix_employee_availability_employee_id'), table_name='employee_availability')
    op.drop_table('employee_availability')
    op.drop_index(op.f('ix_brand_processes_process_id'), table_name='brand_processes')
    op.drop_index(op.f('ix_brand_processes_brand_id'), table_name='brand_processes')
    op.drop_table('brand_processes')
    op.drop_index(op.f('ix_employees_pod_id'), table_name='employees')
    op.drop_table('employees')
    op.drop_index(op.f('ix_brands_pod_id'), table_name='brands')
    op.drop_table('brands')
    op.drop_table('system_settings')
    op.drop_table('processes')
    op.drop_table('pods')
    # ### end Alembic commands ###
