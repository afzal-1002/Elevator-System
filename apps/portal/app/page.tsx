"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Wrench } from "lucide-react";
import { api } from "@/lib/api";
import { getTrackedTicketIds } from "@/lib/tracking";
import type { TicketTracking } from "@/lib/types";
import { statusTone } from "@/lib/status";
import { Badge, Card, Skeleton } from "@/components/ui/card";

export default function HomePage() {
  const [trackedIds, setTrackedIds] = useState<string[]>([]);
  useEffect(() => {
    // localStorage is a browser-only API — this has to run after mount, not
    // during render, or server and client would render different HTML.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setTrackedIds(getTrackedTicketIds().slice(0, 3));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Elevator not working? 🛗</h1>
        <p className="mt-1 text-[14px] text-[var(--muted)]">
          No account needed — pick your building, tell us what&apos;s wrong, and we&apos;ll send a technician.
        </p>
      </div>

      <Link href="/report?type=emergency" className="block">
        <div className="flex items-center gap-4 rounded-[var(--radius)] bg-gradient-to-br from-[var(--emergency)] to-[var(--emergency-2)] px-6 py-6 text-white shadow-sm shadow-red-900/20 transition active:scale-[0.99]">
          <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-white/15">
            <AlertTriangle className="h-7 w-7" />
          </span>
          <div>
            <p className="text-[12.5px] font-semibold uppercase tracking-wide text-white/80">Someone is stuck</p>
            <p className="text-xl font-bold">Report an emergency</p>
            <p className="mt-0.5 text-[13.5px] text-white/85">Jumps the queue — nearest technician is dispatched immediately.</p>
          </div>
        </div>
      </Link>

      <Link href="/report?type=normal" className="block">
        <div className="flex items-center gap-4 rounded-[var(--radius)] border border-[var(--line)] bg-white px-6 py-6 shadow-sm transition active:scale-[0.99]">
          <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-[var(--accent)]">
            <Wrench className="h-7 w-7" />
          </span>
          <div>
            <p className="text-[12.5px] font-semibold uppercase tracking-wide text-[var(--muted)]">Not urgent</p>
            <p className="text-xl font-bold">Report a normal issue</p>
            <p className="mt-0.5 text-[13.5px] text-[var(--muted)]">Door won&apos;t close, light out, noise, inspection due…</p>
          </div>
        </div>
      </Link>

      {trackedIds.length > 0 && (
        <div>
          <h2 className="text-[15px] font-bold">Your recent reports</h2>
          <div className="mt-3 space-y-2">
            {trackedIds.map((id) => (
              <RecentReport key={id} id={id} />
            ))}
          </div>
          <Link href="/reports" className="mt-2 inline-block text-[13.5px] font-semibold text-[var(--accent)]">
            View all my reports →
          </Link>
        </div>
      )}
    </div>
  );
}

function RecentReport({ id }: { id: string }) {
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
      <Card className="flex items-center justify-between gap-3 transition hover:border-[var(--accent)]/40">
        <div className="min-w-0">
          <p className="truncate text-[14px] font-semibold">
            {ticket.building_name} · {ticket.elevator_label}
          </p>
          <p className="text-[12.5px] text-[var(--muted)]">{ticket.public_number}</p>
        </div>
        <Badge tone={ticket.report_type === "EMERGENCY" ? "emergency" : statusTone(ticket.status)}>
          {ticket.status_label}
        </Badge>
      </Card>
    </Link>
  );
}
