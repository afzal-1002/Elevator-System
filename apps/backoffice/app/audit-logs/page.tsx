"use client";

import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, ApiError } from "@/lib/api";
import { EmptyState, ErrorState, PageHeader, Panel, TableSkeleton, Td, Th } from "@/components/ui";

type AuditLog = { id: string; actor_name: string | null; action: string; resource_type: string; resource_id: string | null; created_at: string };
type Page = { items: AuditLog[]; total: number };

const PAGE_SIZE = 50;

export default function AuditLogsPage() {
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["audit", page],
    queryFn: () => api<Page>(`/api/v1/admin/audit-logs?page=${page}&page_size=${PAGE_SIZE}`),
    placeholderData: keepPreviousData,
  });

  const total = query.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div>
      <PageHeader title="Audit log" description="Administrative and workflow actions recorded across the platform." />
      <Panel className="overflow-x-auto">
        <table className="w-full">
          <thead className="border-b border-[var(--line)] bg-[#f7f9fb]">
            <tr>
              <Th>When</Th>
              <Th>Actor</Th>
              <Th>Action</Th>
              <Th>Resource</Th>
            </tr>
          </thead>
          <tbody>
            {query.isLoading && <TableSkeleton rows={10} cols={4} />}
            {(query.data?.items ?? []).map((row) => (
              <tr key={row.id} className="border-b border-[var(--line)] last:border-0">
                <Td className="whitespace-nowrap text-[var(--muted)]">{new Date(row.created_at).toLocaleString()}</Td>
                <Td>{row.actor_name ?? "System"}</Td>
                <Td className="font-mono text-[12px]">{row.action}</Td>
                <Td>
                  {row.resource_type}
                  {row.resource_id ? ` · ${row.resource_id.slice(0, 8)}` : ""}
                </Td>
              </tr>
            ))}
          </tbody>
        </table>
        {!query.isLoading && !query.isError && (query.data?.items.length ?? 0) === 0 && (
          <EmptyState title="No activity recorded yet" description="Administrative actions will be logged here as they happen." />
        )}
        {query.isError && (
          <ErrorState description={query.error instanceof ApiError ? query.error.message : "Unable to load the audit log."} onRetry={() => void query.refetch()} />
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
