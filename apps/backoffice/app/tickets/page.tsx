"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, ApiError } from "@/lib/api";
import { statusLabel, statusTone } from "@/lib/status";
import { Badge, EmptyState, ErrorState, Input, PageHeader, Panel, Select, TableSkeleton, Td, Th } from "@/components/ui";

type Ticket = {
  id: string;
  public_number: string;
  description: string;
  status: string;
  report_type: string;
  issue_type_label: string | null;
  building_name: string | null;
  elevator_label: string | null;
  created_at: string;
};
type Page = { items: Ticket[]; total: number };

const STATUSES = ["SUBMITTED", "QUEUED", "ASSIGNED", "ON_SITE", "RESOLVED", "CLOSED", "CANCELLED"];
const PAGE_SIZE = 25;

export default function TicketsPage() {
  const [status, setStatus] = useState("");
  const [reportType, setReportType] = useState("");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);

  const query = useQuery({
    queryKey: ["tickets", status, reportType, q, page],
    queryFn: () => {
      const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
      if (status) params.set("status", status);
      if (reportType) params.set("report_type", reportType);
      if (q) params.set("q", q);
      return api<Page>(`/api/v1/tickets?${params.toString()}`);
    },
    placeholderData: keepPreviousData,
  });

  const total = query.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  function updateFilter(setter: (value: string) => void, value: string) {
    setter(value);
    setPage(1);
  }

  return (
    <div>
      <PageHeader title="Tickets" description={query.isLoading ? "Loading…" : `${total} ${total === 1 ? "record" : "records"}`} />
      <div className="mb-3 flex flex-wrap gap-2">
        <Input placeholder="Search number or description" className="min-w-[240px] flex-1" value={q} onChange={(e) => updateFilter(setQ, e.target.value)} />
        <Select value={reportType} onChange={(e) => updateFilter(setReportType, e.target.value)}>
          <option value="">All types</option>
          <option value="EMERGENCY">Emergency</option>
          <option value="NORMAL">Normal</option>
        </Select>
        <Select value={status} onChange={(e) => updateFilter(setStatus, e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((item) => (
            <option key={item} value={item}>
              {statusLabel(item)}
            </option>
          ))}
        </Select>
      </div>
      <Panel className="overflow-x-auto">
        <table className="w-full">
          <thead className="border-b border-[var(--line)] bg-[#f7f9fb]">
            <tr>
              <Th>Number</Th>
              <Th>Type</Th>
              <Th>Building / Elevator</Th>
              <Th>Issue</Th>
              <Th>Status</Th>
            </tr>
          </thead>
          <tbody>
            {query.isLoading && <TableSkeleton rows={8} cols={5} />}
            {(query.data?.items ?? []).map((ticket) => (
              <tr key={ticket.id} className={`border-b border-[var(--line)] last:border-0 hover:bg-[#fafbfc] ${ticket.report_type === "EMERGENCY" ? "bg-[var(--emergency-soft)]" : ""}`}>
                <Td>
                  <Link className="font-medium text-[var(--accent)]" href={`/tickets/${ticket.id}`}>
                    {ticket.public_number}
                  </Link>
                </Td>
                <Td>{ticket.report_type === "EMERGENCY" ? <Badge tone="emergency">Emergency</Badge> : <span className="text-[var(--muted)]">Normal</span>}</Td>
                <Td>
                  {ticket.building_name} · {ticket.elevator_label}
                </Td>
                <Td>{ticket.issue_type_label ?? "—"}</Td>
                <Td>
                  <Badge tone={statusTone(ticket.status)}>{statusLabel(ticket.status)}</Badge>
                </Td>
              </tr>
            ))}
          </tbody>
        </table>
        {!query.isLoading && !query.isError && (query.data?.items.length ?? 0) === 0 && (
          <EmptyState
            title="No tickets match these filters"
            description={status || reportType || q ? "Try clearing a filter to see more results." : "New reports will appear here once residents submit them."}
          />
        )}
        {query.isError && (
          <ErrorState description={query.error instanceof ApiError ? query.error.message : "Unable to load tickets."} onRetry={() => void query.refetch()} />
        )}
      </Panel>
      {totalPages > 1 && (
        <div className="mt-3 flex items-center justify-between text-[13px] text-[var(--muted)]">
          <span>
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              className="rounded border border-[var(--line)] bg-white px-3 py-1 disabled:cursor-not-allowed disabled:opacity-50"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Previous
            </button>
            <button
              className="rounded border border-[var(--line)] bg-white px-3 py-1 disabled:cursor-not-allowed disabled:opacity-50"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
