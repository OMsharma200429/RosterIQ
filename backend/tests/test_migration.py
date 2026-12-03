"""Phase 1 gate: the migration builds the schema, matches the models, and is reversible."""
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from app.models import Base
from tests.conftest import alembic_config

EXPECTED_TABLES = {
    "users", "pods", "employees", "brands", "processes", "brand_processes",
    "coverage_rules", "employee_assignments", "employee_availability",
    "leave_requests", "public_holidays", "rosters", "roster_entries",
    "roster_assignments", "conflicts", "audit_logs", "system_settings",
}


def user_tables(engine):
    return set(inspect(engine).get_table_names()) - {"alembic_version"}


def test_migration_creates_exactly_the_17_expected_tables(engine):
    assert user_tables(engine) == EXPECTED_TABLES


def test_models_and_migration_have_the_same_table_set(engine):
    assert set(Base.metadata.tables) == EXPECTED_TABLES


def test_single_migration_head(test_url):
    script = ScriptDirectory.from_config(alembic_config(test_url))
    assert len(script.get_heads()) == 1


def test_no_drift_between_models_and_database(engine):
    """If the models and the migration disagree, Alembic would want to generate changes."""
    with engine.connect() as conn:
        ctx = MigrationContext.configure(
            conn, opts={"compare_type": True, "compare_server_default": True}
        )
        diff = compare_metadata(ctx, Base.metadata)
    assert diff == [], f"schema drift detected: {diff}"


def test_circular_pod_lead_fk_exists(engine):
    """Regression test: Alembic silently drops use_alter FKs inside create_table."""
    fks = inspect(engine).get_foreign_keys("pods")
    lead = [f for f in fks if f["constrained_columns"] == ["lead_employee_id"]]
    assert len(lead) == 1
    assert lead[0]["referred_table"] == "employees"
    assert lead[0]["options"].get("ondelete") == "SET NULL"


def test_every_enum_column_has_a_named_check_constraint(engine):
    insp = inspect(engine)
    expected = {
        ("users", "user_role"), ("employees", "employment_status"),
        ("brands", "entity_status"), ("processes", "entity_status"),
        ("employee_assignments", "assignment_role"),
        ("employee_availability", "availability_kind"),
        ("leave_requests", "leave_type"), ("leave_requests", "leave_status"),
        ("rosters", "roster_status"), ("roster_entries", "day_status"),
        ("roster_entries", "entry_source"), ("roster_assignments", "assignment_kind"),
        ("conflicts", "conflict_type"), ("conflicts", "conflict_severity"),
        ("conflicts", "conflict_status"),
    }
    for table, enum_name in expected:
        names = {c["name"] for c in insp.get_check_constraints(table)}
        assert f"ck_{table}_{enum_name}" in names, f"missing CHECK ck_{table}_{enum_name}"


def test_downgrade_to_base_then_upgrade_again(engine, test_url):
    """The migration must be fully reversible (and re-appliable)."""
    cfg = alembic_config(test_url)
    try:
        command.downgrade(cfg, "base")
        assert user_tables(engine) == set()
        with engine.connect() as conn:
            # alembic_version is Alembic's own bookkeeping table, not part of our schema
            leftovers = conn.execute(text(
                "select count(*) from pg_constraint c "
                "where c.connamespace = 'public'::regnamespace "
                "and c.conrelid <> 'public.alembic_version'::regclass"
            )).scalar()
        assert leftovers == 0, "downgrade left constraints behind"
    finally:
        command.upgrade(cfg, "head")  # always restore, so later tests are unaffected
    assert user_tables(engine) == EXPECTED_TABLES
