"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronRight, PlusCircle } from "lucide-react";
import { api } from "@/lib/api";
import { getTrackedTicketIds } from "@/lib/tracking";
import { statusTone } from "@/lib/status";
import type { TicketTracking } from "@/lib/types";
import { Badge, Card, EmptyState, Skeleton } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function ReportsPage() {
  const [ids, setIds] = useState<string[] | null>(null);
  useEffect(() => {
    // localStorage is a browser-only API — this has to run after mount, not
    // during render, or server and client would render different HTML.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setIds(getTrackedTicketIds());
  }, []);

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">My reports</h1>
        <Link href="/report">
          <Button variant="secondary">
            <PlusCircle className="h-4 w-4" />
            New report
          </Button>
        </Link>
      </div>
      <p className="mt-1 text-[13.5px] text-[var(--muted)]">
        Remembered on this device only — no account, so nothing to sign into on another phone.
      </p>
      <div className="mt-6 space-y-3">
        {ids === null && (
          <>
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-16 w-full" />
          </>
        )}
        {ids !== null && ids.length === 0 && (
          <Card>
            <EmptyState title="No reports yet on this device" description="Reports you submit will show up here so you can check their status." />
          </Card>
        )}
        {(ids ?? []).map((id) => (
          <TrackedRow key={id} id={id} />
        ))}
      </div>
    </div>
  );
}

function TrackedRow({ id }: { id: string }) {
  const query = useQuery({
    queryKey: ["track", id],
    queryFn: () => api<TicketTracking>(`/api/v1/tickets/track/${id}`),
    retry: false,
  });
  if (query.isLoading) return <Skeleton className="h-16 w-full" />;
  if (query.isError || !query.data) return null;
  const ticket = query.data;
  return (
    <Link href={`/reports/${id}`}>
      <Card className="flex items-center justify-between gap-3 transition hover:border-[var(--accent)]/40 hover:shadow-md">
        <div className="min-w-0">
          <p className="truncate font-semibold">
            {ticket.building_name} · {ticket.elevator_label}
          </p>
          <p className="truncate text-[13.5px] text-[var(--muted)]">
            {ticket.public_number}
            {ticket.issue_type_label ? ` · ${ticket.issue_type_label}` : ""}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <Badge tone={ticket.report_type === "EMERGENCY" ? "emergency" : statusTone(ticket.status)}>{ticket.status_label}</Badge>
          <ChevronRight className="h-4 w-4 text-[var(--muted)]" />
        </div>
      </Card>
    </Link>
  );
}
