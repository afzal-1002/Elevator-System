export type StatusTone = "default" | "ok" | "warn" | "bad" | "emergency";

const STATUS_TONE: Record<string, StatusTone> = {
  SUBMITTED: "default",
  QUEUED: "warn",
  ASSIGNED: "default",
  ON_SITE: "default",
  RESOLVED: "ok",
  CLOSED: "ok",
  CANCELLED: "bad",
};

export function statusTone(status: string): StatusTone {
  return STATUS_TONE[status] ?? "default";
}
