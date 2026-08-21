"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { EmptyState, ErrorState, PageHeader, Panel, Skeleton } from "@/components/ui";

type Summary = {
  open_tickets: number;
  emergency_open: number;
  queued: number;
  resolved_total: number;
  technicians_available: number;
  buildings: number;
  technicians_total: number;
};

type AssignedTicket = {
  id: string;
  public_number: string;
  description: string;
  status: string;
  report_type: string;
  building_name: string | null;
  elevator_label: string | null;
};

export default function DashboardPage() {
  const user = useAuth((s) => s.user);
  const isTechnicianOnly = user?.roles.includes("TECHNICIAN") && !user.roles.includes("ADMIN");

  const summary = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<Summary>("/api/v1/admin/dashboard"),
    enabled: !isTechnicianOnly,
  });
  const mine = useQuery({
    queryKey: ["my-assigned"],
    queryFn: () => api<{ items: AssignedTicket[] }>("/api/v1/tickets?page_size=50"),
    enabled: Boolean(isTechnicianOnly),
  });

  if (isTechnicianOnly) {
    const items = mine.data?.items ?? [];
    const emergency = items.filter((t) => t.report_type === "EMERGENCY" && !["RESOLVED", "CLOSED", "CANCELLED"].includes(t.status));
    const normal = items.filter((t) => t.report_type !== "EMERGENCY" && !["RESOLVED", "CLOSED", "CANCELLED"].includes(t.status));
    return (
      <div>
        <PageHeader title="Your assigned work" description="Tickets currently routed to you." />
        {mine.isLoading && <Skeleton className="h-64 w-full" />}
        {mine.isError && (
          <Panel>
            <ErrorState description={mine.error instanceof ApiError ? mine.error.message : "Unable to load your tickets."} onRetry={() => void mine.refetch()} />
          </Panel>
        )}
        {!mine.isLoading && !mine.isError && (
          <>
            {emergency.length > 0 && (
              <Panel className="mb-4 border-[var(--emergency)] bg-[var(--emergency-soft)] p-4">
                <h2 className="text-[13px] font-semibold text-[var(--emergency)]">Emergencies — handle first</h2>
                <div className="mt-2 divide-y divide-[var(--line)]">
                  {emergency.map((ticket) => (
                    <Link key={ticket.id} href={`/tickets/${ticket.id}`} className="block py-2.5">
                      <p className="text-[13px] font-medium">
                        {ticket.building_name} · {ticket.elevator_label}
                      </p>
                      <p className="text-[12px] text-[var(--muted)]">{ticket.public_number}</p>
                    </Link>
                  ))}
                </div>
              </Panel>
            )}
            <Panel className="p-4">
              <h2 className="text-[13px] font-semibold">Normal service</h2>
              <div className="mt-2 divide-y divide-[var(--line)]">
                {normal.length === 0 && <p className="py-3 text-[13px] text-[var(--muted)]">Nothing here right now.</p>}
                {normal.map((ticket) => (
                  <Link key={ticket.id} href={`/tickets/${ticket.id}`} className="block py-2.5">
                    <p className="text-[13px] font-medium">
                      {ticket.building_name} · {ticket.elevator_label}
                    </p>
                    <p className="text-[12px] text-[var(--muted)]">{ticket.public_number}</p>
                  </Link>
                ))}
              </div>
            </Panel>
          </>
        )}
      </div>
    );
  }

  if (summary.isError) {
    return (
      <div>
        <PageHeader title="Operations dashboard" />
        <Panel>
          <ErrorState description={summary.error instanceof ApiError ? summary.error.message : "Unable to load dashboard data."} onRetry={() => void summary.refetch()} />
        </Panel>
      </div>
    );
  }

  const data = summary.data;
  const cards: [string, number | undefined, boolean?][] = [
    ["Open tickets", data?.open_tickets],
    ["Emergencies open", data?.emergency_open, true],
    ["Queued (no technician)", data?.queued],
    ["Resolved / closed", data?.resolved_total],
    ["Technicians available", data?.technicians_available],
    ["Technicians total", data?.technicians_total],
    ["Active buildings", data?.buildings],
  ];

  return (
    <div>
      <PageHeader title="Operations dashboard" description="Live snapshot of service activity." />
      <div className="grid gap-3 md:grid-cols-4">
        {cards.map(([label, value, alert]) => (
          <Panel key={label} className={`p-4 ${alert && value ? "border-[var(--emergency)] bg-[var(--emergency-soft)]" : ""}`}>
            <p className="text-[12px] text-[var(--muted)]">{label}</p>
            {summary.isLoading ? (
              <Skeleton className="mt-2 h-7 w-16" />
            ) : (
              <p className={`mt-1 text-2xl font-semibold tabular-nums ${alert && value ? "text-[var(--emergency)]" : ""}`}>{value ?? "—"}</p>
            )}
          </Panel>
        ))}
      </div>
      <div className="mt-4 grid gap-3 md:grid-cols-2">
        <Link href="/tickets?status=QUEUED">
          <Panel className="p-4 hover:bg-[#fafbfc]">
            <p className="text-[13px] font-semibold">Review queued tickets →</p>
            <p className="mt-1 text-[12px] text-[var(--muted)]">Tickets waiting for manual technician assignment.</p>
          </Panel>
        </Link>
        <Link href="/buildings">
          <Panel className="p-4 hover:bg-[#fafbfc]">
            <p className="text-[13px] font-semibold">Manage buildings →</p>
            <p className="mt-1 text-[12px] text-[var(--muted)]">Add a building or elevator.</p>
          </Panel>
        </Link>
      </div>
      {!summary.isLoading && data && data.open_tickets === 0 && (
        <Panel className="mt-4 p-4">
          <EmptyState title="No open tickets" description="Everything is caught up." />
        </Panel>
      )}
    </div>
  );
}
