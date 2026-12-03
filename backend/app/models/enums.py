"""Every enumerated value used by the data model.

They are stored in the database as plain VARCHAR guarded by a CHECK constraint
(not native PostgreSQL ENUM types) so that adding a value later is a simple,
reversible migration.
"""
import enum


class UserRole(str, enum.Enum):
    OPS_MANAGER = "OPS_MANAGER"
    POD_LEAD = "POD_LEAD"
    EMPLOYEE = "EMPLOYEE"


class EmploymentStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class EntityStatus(str, enum.Enum):
    """Used for brands and processes."""
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class AssignmentRole(str, enum.Enum):
    PRIMARY = "PRIMARY"   # normally works this brand/process
    BACKUP = "BACKUP"     # may be used to cover gaps (must pass the same checks)


class AvailabilityKind(str, enum.Enum):
    WEEKLY_OFF = "WEEKLY_OFF"      # recurring weekday off (mandatory or preferred)
    UNAVAILABLE = "UNAVAILABLE"    # a date range during which the person cannot work


class LeaveType(str, enum.Enum):
    LEAVE = "LEAVE"
    COMP_OFF = "COMP_OFF"


class LeaveStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class RosterStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"


class DayStatus(str, enum.Enum):
    WORKING = "WORKING"
    WEEKLY_OFF = "WEEKLY_OFF"
    LEAVE = "LEAVE"
    COMP_OFF = "COMP_OFF"
    HOLIDAY = "HOLIDAY"
    UNAVAILABLE = "UNAVAILABLE"
    NOT_REQUIRED = "NOT_REQUIRED"  # every process the person is assigned to is closed that day


class EntrySource(str, enum.Enum):
    AUTO = "AUTO"
    MANUAL = "MANUAL"


class AssignmentKind(str, enum.Enum):
    PRIMARY = "PRIMARY"
    BACKUP_FILL = "BACKUP_FILL"


class ConflictType(str, enum.Enum):
    COVERAGE_GAP = "COVERAGE_GAP"                    # 0 of N required are working
    INSUFFICIENT_STAFFING = "INSUFFICIENT_STAFFING"  # more than 0 but fewer than N
    EMPLOYEE_UNAVAILABLE = "EMPLOYEE_UNAVAILABLE"
    OVERLAPPING_ASSIGNMENT = "OVERLAPPING_ASSIGNMENT"
    WEEKLY_OFF_CONFLICT = "WEEKLY_OFF_CONFLICT"
    RULE_VIOLATION = "RULE_VIOLATION"


class ConflictSeverity(str, enum.Enum):
    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    INFO = "INFO"


class ConflictStatus(str, enum.Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
