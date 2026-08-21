"use client";

import Link from "next/link";
import { ArrowLeft, CheckCircle2, Circle, Loader2 } from "lucide-react";
import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { api, ApiError } from "@/lib/api";
import { forgetTicket } from "@/lib/tracking";
import type { TicketTracking } from "@/lib/types";
import { Card, ErrorState, Skeleton } from "@/components/ui/card";

const ACTIVE_STATUSES = new Set(["SUBMITTED", "QUEUED", "ASSIGNED", "ON_SITE"]);

function timelineSteps(ticket: TicketTracking) {
  const resolvedLabel = ticket.report_type === "EMERGENCY" ? "Doors opened — help arrived" : "Issue resolved";
  return [
    { key: "received", label: "Report received", done: true, at: ticket.created_at },
    { key: "assigned", label: "Help is coming", done: Boolean(ticket.assigned_at), at: ticket.assigned_at },
    { key: "on_site", label: "Technician arrived", done: Boolean(ticket.on_site_at), at: ticket.on_site_at },
    { key: "resolved", label: resolvedLabel, done: Boolean(ticket.resolved_at), at: ticket.resolved_at },
  ];
}

export default function TrackTicketPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const query = useQuery({
    queryKey: ["track", params.id],
    queryFn: () => api<TicketTracking>(`/api/v1/tickets/track/${params.id}`),
    refetchInterval: (q) => {
      const status = q.state.data?.status;
      return status && ACTIVE_STATUSES.has(status) ? 6000 : false;
    },
  });

  if (query.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-6 w-40" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (query.isError || !query.data) {
    return (
      <Card>
        <ErrorState
          description={query.error instanceof ApiError ? query.error.message : "This report could not be found."}
          onRetry={() => void query.refetch()}
        />
      </Card>
    );
  }

  const ticket = query.data;
  const isEmergency = ticket.report_type === "EMERGENCY";
  const isActive = ACTIVE_STATUSES.has(ticket.status);
  const steps = timelineSteps(ticket);

  return (
    <div className="space-y-5">
      <Link href="/reports" className="inline-flex items-center gap-1.5 text-[14px] font-medium text-[var(--muted)] hover:text-[var(--ink)]">
        <ArrowLeft className="h-4 w-4" />
        Back to my reports
      </Link>

      <div
        className={`rounded-[var(--radius)] px-6 py-6 text-white shadow-sm ${
          isEmergency ? "bg-gradient-to-br from-[var(--emergency)] to-[var(--emergency-2)]" : "bg-gradient-to-br from-[var(--accent)] to-[var(--accent-2)]"
        }`}
      >
        <p className="text-[12.5px] font-medium text-white/80">{ticket.public_number}</p>
        <h1 className="mt-1 text-2xl font-bold">{ticket.status_label}</h1>
        <p className="mt-1 text-[14px] text-white/90">
          {ticket.building_name} · {ticket.elevator_label}
          {ticket.issue_type_label ? ` · ${ticket.issue_type_label}` : ""}
        </p>
        {ticket.technician_first_name && (
          <p className="mt-2 text-[14px] font-semibold text-white/95">
            {ticket.technician_first_name} is on the case.
          </p>
        )}
        {isActive && (
          <p className="mt-3 flex items-center gap-1.5 text-[12.5px] text-white/75">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            This page updates automatically
          </p>
        )}
      </div>

      <Card>
        <h2 className="text-[15px] font-bold">Status</h2>
        <ol className="mt-4 space-y-4">
          {steps.map((step) => (
            <li key={step.key} className="flex items-start gap-3">
              {step.done ? (
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[var(--ok)]" />
              ) : (
                <Circle className="mt-0.5 h-5 w-5 shrink-0 text-[var(--line)]" />
              )}
              <div>
                <p className={`text-[14px] font-semibold ${step.done ? "" : "text-[var(--muted)]"}`}>{step.label}</p>
                {step.at && <p className="text-[12px] text-[var(--muted)]">{new Date(step.at).toLocaleString()}</p>}
              </div>
            </li>
          ))}
        </ol>
      </Card>

      {ticket.status === "CANCELLED" && (
        <Card className="border-[var(--danger)] bg-[var(--danger-soft)]">
          <p className="text-[14px] font-semibold text-[var(--danger)]">This report was cancelled.</p>
        </Card>
      )}

      <button
        type="button"
        onClick={() => {
          forgetTicket(params.id);
          router.push("/reports");
        }}
        className="text-[12.5px] text-[var(--muted)] underline decoration-dotted underline-offset-4 hover:text-[var(--ink)]"
      >
        Remove from this device
      </button>
    </div>
  );
}
