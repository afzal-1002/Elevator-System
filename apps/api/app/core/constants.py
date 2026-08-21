ROLE_TECHNICIAN = "TECHNICIAN"
ROLE_ADMIN = "ADMIN"

PERM_TICKETS_READ_ASSIGNED = "tickets.read_assigned"
PERM_TICKETS_UPDATE_ASSIGNED = "tickets.update_assigned"

PERM_TICKETS_READ_ALL = "tickets.read_all"
PERM_TICKETS_ASSIGN = "tickets.assign"
PERM_TICKETS_MANAGE = "tickets.manage"
PERM_BUILDINGS_MANAGE = "buildings.manage"
PERM_TECHNICIANS_MANAGE = "technicians.manage"
PERM_USERS_MANAGE = "users.manage"
PERM_AUDIT_READ = "audit.read"
PERM_SETTINGS_MANAGE = "settings.manage"
PERM_PROFILE_READ = "profile.read"
PERM_PROFILE_UPDATE = "profile.update"

ALL_PERMISSIONS = [
    (PERM_TICKETS_READ_ASSIGNED, "Read assigned tickets"),
    (PERM_TICKETS_UPDATE_ASSIGNED, "Update assigned tickets"),
    (PERM_TICKETS_READ_ALL, "Read all tickets"),
    (PERM_TICKETS_ASSIGN, "Assign technicians to tickets"),
    (PERM_TICKETS_MANAGE, "Manage any ticket"),
    (PERM_BUILDINGS_MANAGE, "Manage buildings and elevators"),
    (PERM_TECHNICIANS_MANAGE, "Manage technicians"),
    (PERM_USERS_MANAGE, "Manage staff users"),
    (PERM_AUDIT_READ, "Read audit logs"),
    (PERM_SETTINGS_MANAGE, "Manage settings"),
    (PERM_PROFILE_READ, "Read own profile"),
    (PERM_PROFILE_UPDATE, "Update own profile"),
]

ROLE_PERMISSION_MAP: dict[str, list[str]] = {
    ROLE_TECHNICIAN: [
        PERM_PROFILE_READ,
        PERM_PROFILE_UPDATE,
        PERM_TICKETS_READ_ASSIGNED,
        PERM_TICKETS_UPDATE_ASSIGNED,
    ],
    ROLE_ADMIN: [code for code, _ in ALL_PERMISSIONS],
}

# Report type — chosen by the reporter before anything else. Emergency reports
# (someone stuck in a cabin) always jump the dispatch queue; normal reports go
# through the plain least-busy/nearest technician pick with no urgency.
REPORT_TYPE_EMERGENCY = "EMERGENCY"
REPORT_TYPE_NORMAL = "NORMAL"
REPORT_TYPES = (REPORT_TYPE_EMERGENCY, REPORT_TYPE_NORMAL)

# Issue type — only meaningful for NORMAL reports; an emergency report doesn't
# need one (the problem is simply "someone is stuck").
ISSUE_TYPE_DOOR_NOT_CLOSING = "DOOR_NOT_CLOSING"
ISSUE_TYPE_LIGHT_OUT = "LIGHT_OUT"
ISSUE_TYPE_NOISE = "NOISE"
ISSUE_TYPE_INSPECTION_DUE = "INSPECTION_DUE"
ISSUE_TYPE_OTHER = "OTHER"

ISSUE_TYPE_LABELS: dict[str, str] = {
    ISSUE_TYPE_DOOR_NOT_CLOSING: "Door won't close properly",
    ISSUE_TYPE_LIGHT_OUT: "Cabin light is out",
    ISSUE_TYPE_NOISE: "Weird noise",
    ISSUE_TYPE_INSPECTION_DUE: "Inspection due",
    ISSUE_TYPE_OTHER: "Something else",
}
ISSUE_TYPES = tuple(ISSUE_TYPE_LABELS)

# Status machine — deliberately small. A ticket is either waiting for a
# technician, has one on the way, has one on site, or is done.
STATUS_SUBMITTED = "SUBMITTED"
# No technician was available at submission time — waiting for one to free up
# or for staff to assign manually. Rare for emergencies (they jump the queue
# ahead of everything else first), but always possible if every technician is
# already out.
STATUS_QUEUED = "QUEUED"
STATUS_ASSIGNED = "ASSIGNED"
STATUS_ON_SITE = "ON_SITE"
STATUS_RESOLVED = "RESOLVED"
STATUS_CLOSED = "CLOSED"
STATUS_CANCELLED = "CANCELLED"

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    STATUS_SUBMITTED: {STATUS_QUEUED, STATUS_ASSIGNED, STATUS_CANCELLED},
    STATUS_QUEUED: {STATUS_ASSIGNED, STATUS_CANCELLED},
    STATUS_ASSIGNED: {STATUS_ON_SITE, STATUS_CANCELLED},
    STATUS_ON_SITE: {STATUS_RESOLVED},
    STATUS_RESOLVED: {STATUS_CLOSED},
    STATUS_CLOSED: set(),
    STATUS_CANCELLED: set(),
}

ACTIVE_TICKET_STATUSES = {STATUS_SUBMITTED, STATUS_QUEUED, STATUS_ASSIGNED, STATUS_ON_SITE}

# Shown to the reporter on the public tracking page — no login, so this is the
# only feedback they get. Kept short and reassuring; emergency phrasing leans
# into "help is coming" language specifically because that's what was asked for.
STATUS_TRACKING_LABEL: dict[str, str] = {
    STATUS_SUBMITTED: "Report received",
    STATUS_QUEUED: "Waiting for the next available technician",
    STATUS_ASSIGNED: "Help is coming",
    STATUS_ON_SITE: "Technician arrived",
    STATUS_RESOLVED: "Resolved",
    STATUS_CLOSED: "Closed",
    STATUS_CANCELLED: "Cancelled",
}
