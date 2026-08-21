# Mirrors app/core/constants.py on the API — kept in sync by hand, the same
# way apps/portal/lib/issue-types.ts does, since it's a small, rarely-changing
# fixed list and this bot has no other reason to import the API's package.

REPORT_TYPE_EMERGENCY = "EMERGENCY"
REPORT_TYPE_NORMAL = "NORMAL"

ISSUE_TYPES: list[tuple[str, str]] = [
    ("DOOR_NOT_CLOSING", "🚪 Door won't close properly"),
    ("LIGHT_OUT", "💡 Cabin light is out"),
    ("NOISE", "🔊 Weird noise"),
    ("INSPECTION_DUE", "📋 Inspection due"),
    ("OTHER", "❓ Something else"),
]
