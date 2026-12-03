"""Importing this package registers every model on Base.metadata
(Alembic's env.py and the tests rely on that)."""
from app.models.assignment import EmployeeAssignment
from app.models.audit_log import AuditLog
from app.models.availability import EmployeeAvailability
from app.models.base import Base
from app.models.brand import Brand
from app.models.brand_process import BrandProcess
from app.models.conflict import Conflict
from app.models.coverage_rule import CoverageRule
from app.models.employee import Employee
from app.models.holiday import PublicHoliday
from app.models.leave import LeaveRequest
from app.models.pod import Pod
from app.models.process import Process
from app.models.roster import Roster, RosterAssignment, RosterEntry
from app.models.system_setting import SystemSetting
from app.models.user import User

__all__ = [
    "Base", "AuditLog", "Brand", "BrandProcess", "Conflict", "CoverageRule",
    "Employee", "EmployeeAssignment", "EmployeeAvailability", "LeaveRequest",
    "Pod", "Process", "PublicHoliday", "Roster", "RosterAssignment", "RosterEntry",
    "SystemSetting", "User",
]
