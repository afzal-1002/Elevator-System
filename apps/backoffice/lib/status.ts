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

const STATUS_LABEL: Record<string, string> = {
  SUBMITTED: "Submitted",
  QUEUED: "Queued",
  ASSIGNED: "Assigned",
  ON_SITE: "On site",
  RESOLVED: "Resolved",
  CLOSED: "Closed",
  CANCELLED: "Cancelled",
};

export function statusTone(status: string): StatusTone {
  return STATUS_TONE[status] ?? "default";
}

export function statusLabel(status: string): string {
  return STATUS_LABEL[status] ?? status;
}

const TERMINAL_STATUSES = new Set(["RESOLVED", "CLOSED", "CANCELLED"]);

export function isTerminalStatus(status: string): boolean {
  return TERMINAL_STATUSES.has(status);
}

/**
 * Mirrors the status machine enforced by `TicketStatusService` in the API
 * (see apps/api/app/core/constants.py). Used to only show actions the
 * backend will actually accept.
 */
export const ticketActions = {
  canMarkOnSite: (status: string) => status === "ASSIGNED",
  canResolve: (status: string) => status === "ON_SITE",
  canAssign: (status: string) => status === "SUBMITTED" || status === "QUEUED" || status === "ASSIGNED",
  canCancel: (status: string) => !isTerminalStatus(status),
  canClose: (status: string) => status === "RESOLVED",
};
