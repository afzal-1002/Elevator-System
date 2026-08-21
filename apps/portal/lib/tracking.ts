// There is no login, so "my reports" is just a locally-remembered list of
// ticket ids this browser has submitted or opened a tracking link for. The
// ticket id itself is the only thing that gates viewing it (see the API's
// public /tickets/track/{id} endpoint) — this is purely a convenience list,
// not a security boundary.
const STORAGE_KEY = "elevatorfix.tracked_tickets";
const MAX_TRACKED = 20;

type TrackedTicket = { id: string; addedAt: string };

function read(): TrackedTicket[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function write(tickets: TrackedTicket[]) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(tickets));
}

export function trackTicket(id: string) {
  const existing = read().filter((t) => t.id !== id);
  const next = [{ id, addedAt: new Date().toISOString() }, ...existing].slice(0, MAX_TRACKED);
  write(next);
}

export function getTrackedTicketIds(): string[] {
  return read()
    .sort((a, b) => (a.addedAt < b.addedAt ? 1 : -1))
    .map((t) => t.id);
}

export function forgetTicket(id: string) {
  write(read().filter((t) => t.id !== id));
}
