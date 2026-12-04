from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.main import app
from app.core.security import get_db, hash_password, create_token
from app.models import User, EmployeeAssignment, AuditLog, RosterAssignment
from tests.factories import make_pod, make_employee, make_world, make_roster, make_entry
from app.models.enums import (
    UserRole,
    AssignmentKind,
    AssignmentRole,
    RosterStatus,
)


def make_user(session: Session, role=UserRole.OPS_MANAGER, email="manager@test.com"):
    employee_id = None
    if role == UserRole.EMPLOYEE:
        pod = make_pod(session)
        employee = make_employee(session, pod)
        employee_id = employee.id
    user = User(
        email=email,
        password_hash=hash_password("TestPassword@123"),
        full_name="Test User",
        role=role,
        employee_id=employee_id,
        is_active=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def client_for(session: Session):
    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "RosterIQ"


def test_login_success(session):
    make_user(session)

    client = client_for(session)
    response = client.post(
        "/api/auth/login",
        json={"email": "manager@test.com", "password": "TestPassword@123"},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_invalid_password(session):
    make_user(session)

    client = client_for(session)
    response = client.post(
        "/api/auth/login",
        json={"email": "manager@test.com", "password": "WrongPassword"},
    )

    assert response.status_code == 401


def test_login_inactive_user(session):
    user = make_user(session)
    user.is_active = False
    session.commit()

    client = client_for(session)
    response = client.post(
        "/api/auth/login",
        json={"email": "manager@test.com", "password": "TestPassword@123"},
    )

    assert response.status_code == 401


def test_protected_endpoint_requires_authentication(session):
    client = client_for(session)
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_manager_endpoint_rejects_employee_role(session):
    user = make_user(
        session,
        role=UserRole.EMPLOYEE,
        email="employee@test.com",
    )

    # This endpoint is manager-only and does not need an employee record
    # to test the authorization dependency directly.
    from app.core.security import manager
    from fastapi import HTTPException

    try:
        manager(user)
    except HTTPException as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("Expected manager authorization to reject employee")


def test_manager_can_read_system_settings(session):
    user = make_user(session)
    client = client_for(session)
    response = client.get(
        "/api/settings",
        headers={"Authorization": f"Bearer {create_token(user)}"},
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_manager_can_create_and_update_system_setting(session):
    from app.models import SystemSetting

    user = make_user(session)
    client = client_for(session)
    headers = {"Authorization": f"Bearer {create_token(user)}"}

    created = client.put(
        "/api/settings/weekly_offs_per_week",
        json={"value": 1, "description": "Weekly off entitlement"},
        headers=headers,
    )
    assert created.status_code == 200
    assert created.json()["value"] == 1

    updated = client.put(
        "/api/settings/weekly_offs_per_week",
        json={"value": 2},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["value"] == 2
    assert updated.json()["description"] == "Weekly off entitlement"

    saved = session.get(SystemSetting, "weekly_offs_per_week")
    assert saved is not None
    assert saved.value == 2

    logs = session.query(AuditLog).filter(
        AuditLog.entity_type == "system_setting"
    ).all()
    assert len(logs) == 2
    assert logs[-1].after["key"] == "weekly_offs_per_week"


def test_employee_cannot_access_system_settings(session):
    user = make_user(
        session,
        role=UserRole.EMPLOYEE,
        email="employee-settings@test.com",
    )
    client = client_for(session)
    headers = {"Authorization": f"Bearer {create_token(user)}"}

    read_response = client.get("/api/settings", headers=headers)
    write_response = client.put(
        "/api/settings/weekly_offs_per_week",
        json={"value": 2},
        headers=headers,
    )

    assert read_response.status_code == 403
    assert write_response.status_code == 403


def test_manager_can_delete_draft_roster_assignment(session):
    _, employee, _, _, bp = make_world(session)
    roster = make_roster(session)
    entry = make_entry(session, roster, employee)
    assignment = RosterAssignment(
        entry_id=entry.id,
        brand_process_id=bp.id,
        kind=AssignmentKind.PRIMARY,
    )
    session.add(assignment)
    session.flush()
    assignment_id = assignment.id

    user = make_user(session)
    client = client_for(session)
    response = client.delete(
        f"/api/rosters/assignments/{assignment_id}",
        headers={"Authorization": f"Bearer {create_token(user)}"},
    )

    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert session.get(RosterAssignment, assignment_id) is None

    logs = session.query(AuditLog).filter(
        AuditLog.entity_type == "roster_assignments",
        AuditLog.entity_id == assignment_id,
    ).all()
    assert len(logs) == 1
    assert logs[0].action == "roster.assignment.delete"


def test_manager_cannot_delete_published_roster_assignment(session):
    _, employee, _, _, bp = make_world(session)
    roster = make_roster(session)
    roster.status = RosterStatus.PUBLISHED
    roster.published_at = datetime.now(timezone.utc)
    entry = make_entry(session, roster, employee)
    assignment = RosterAssignment(
        entry_id=entry.id,
        brand_process_id=bp.id,
        kind=AssignmentKind.PRIMARY,
    )
    session.add(assignment)
    session.flush()
    assignment_id = assignment.id

    user = make_user(session)
    client = client_for(session)
    response = client.delete(
        f"/api/rosters/assignments/{assignment_id}",
        headers={"Authorization": f"Bearer {create_token(user)}"},
    )

    assert response.status_code == 409
    assert session.get(RosterAssignment, assignment_id) is not None


def test_setting_entry_to_leave_removes_assignments_and_audits(session):
    _, employee, _, _, bp = make_world(session)
    roster = make_roster(session)
    entry = make_entry(session, roster, employee)

    assignment = RosterAssignment(
        entry_id=entry.id,
        brand_process_id=bp.id,
        kind=AssignmentKind.PRIMARY,
    )
    session.add(assignment)
    session.flush()
    assignment_id = assignment.id
    entry_id = entry.id

    user = make_user(session)
    client = client_for(session)
    response = client.patch(
        f"/api/rosters/entries/{entry_id}",
        json={"day_status": "LEAVE", "note": "Approved leave", "is_locked": True},
        headers={"Authorization": f"Bearer {create_token(user)}"},
    )

    assert response.status_code == 200
    assert response.json()["day_status"] == "LEAVE"
    assert session.get(RosterAssignment, assignment_id) is None

    assignment_logs = session.query(AuditLog).filter(
        AuditLog.entity_type == "roster_assignments",
        AuditLog.entity_id == assignment_id,
    ).all()
    assert len(assignment_logs) == 1
    assert assignment_logs[0].action == "roster.assignment.delete"

    entry_logs = session.query(AuditLog).filter(
        AuditLog.entity_type == "roster_entries",
        AuditLog.entity_id == entry_id,
    ).all()
    assert len(entry_logs) == 1
    assert entry_logs[0].action == "roster.entry.update"


def test_roster_assignment_kind_follows_employee_role(session):
    pod, primary_employee, _, _, bp = make_world(session)

    backup_employee = make_employee(
        session,
        pod,
        code="E002",
        full_name="Backup Employee",
    )

    session.add_all([
        EmployeeAssignment(
            employee_id=primary_employee.id,
            brand_process_id=bp.id,
            role=AssignmentRole.PRIMARY,
            priority=0,
            is_active=True,
        ),
        EmployeeAssignment(
            employee_id=backup_employee.id,
            brand_process_id=bp.id,
            role=AssignmentRole.BACKUP,
            priority=10,
            is_active=True,
        ),
    ])

    roster = make_roster(session)
    primary_entry = make_entry(session, roster, primary_employee)
    backup_entry = make_entry(session, roster, backup_employee)

    user = make_user(session)
    client = client_for(session)
    headers = {"Authorization": f"Bearer {create_token(user)}"}

    # The employee's configured role determines the saved assignment kind.
    primary_response = client.post(
        f"/api/rosters/entries/{primary_entry.id}/assignments",
        json={"brand_process_id": bp.id, "kind": "BACKUP_FILL"},
        headers=headers,
    )

    assert primary_response.status_code == 200, primary_response.text
    assert primary_response.json()["kind"] == "PRIMARY"

    backup_response = client.post(
        f"/api/rosters/entries/{backup_entry.id}/assignments",
        json={"brand_process_id": bp.id, "kind": "PRIMARY"},
        headers=headers,
    )

    assert backup_response.status_code == 200, backup_response.text
    assert backup_response.json()["kind"] == "BACKUP_FILL"
