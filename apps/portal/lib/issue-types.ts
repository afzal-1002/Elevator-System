// Mirrors app/core/constants.py::ISSUE_TYPE_LABELS on the API — kept in sync
// by hand since it's a small, rarely-changing fixed list.
export const ISSUE_TYPES: { value: string; label: string }[] = [
  { value: "DOOR_NOT_CLOSING", label: "Door won't close properly" },
  { value: "LIGHT_OUT", label: "Cabin light is out" },
  { value: "NOISE", label: "Weird noise" },
  { value: "INSPECTION_DUE", label: "Inspection due" },
  { value: "OTHER", label: "Something else" },
];
