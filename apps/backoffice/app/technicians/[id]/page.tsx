"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { useParams } from "next/navigation";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { can, useAuth } from "@/lib/auth";
import { statusLabel, statusTone } from "@/lib/status";
import { Badge, Button, EmptyState, ErrorState, Input, Panel, Skeleton, Textarea } from "@/components/ui";

type Technician = {
  id: string;
  full_name: string | null;
  email: string | null;
  phone: string | null;
  is_active: boolean;
  is_available: boolean;
  is_on_leave: boolean;
  active_ticket_count: number;
  specialty: string | null;
  latitude: number | null;
  longitude: number | null;
  telegram_username: string | null;
  telegram_linked: boolean;
};

type TechnicianTicket = { id: string; public_number: string; description: string; status: string; report_type: string };

export default function TechnicianDetailPage() {
  const params = useParams<{ id: string }>();
  const user = useAuth((s) => s.user);
  const client = useQueryClient();
  const canManage = can(user, "technicians.manage");
  const [specialtyDraft, setSpecialtyDraft] = useState<string | null>(null);
  const [telegramDraft, setTelegramDraft] = useState<string | null>(null);

  const technicians = useQuery({ queryKey: ["technicians"], queryFn: () => api<Technician[]>("/api/v1/admin/technicians") });
  const tickets = useQuery({
    queryKey: ["technician-tickets", params.id],
    queryFn: () => api<{ items: TechnicianTicket[] }>(`/api/v1/tickets?technician_id=${params.id}&page_size=50`),
  });

  const update = useMutation({
    mutationFn: (
      payload: Partial<{ is_available: boolean; is_on_leave: boolean; specialty: string; telegram_username: string }>,
    ) => api(`/api/v1/admin/technicians/${params.id}`, { method: "PATCH", body: JSON.stringify(payload) }),
    onSuccess: () => {
      toast.success("Updated");
      setSpecialtyDraft(null);
      setTelegramDraft(null);
      void client.invalidateQueries({ queryKey: ["technicians"] });
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to update technician"),
  });

  if (technicians.isLoading) {
    return (
      <div>
        <Skeleton className="h-8 w-64" />
        <Skeleton className="mt-4 h-40 w-full" />
      </div>
    );
  }

  if (technicians.isError) {
    return (
      <Panel>
        <ErrorState description={technicians.error instanceof ApiError ? technicians.error.message : "Unable to load this technician."} onRetry={() => void technicians.refetch()} />
      </Panel>
    );
  }

  const technician = technicians.data?.find((t) => t.id === params.id);
  if (!technician) {
    return (
      <Panel>
        <EmptyState title="Technician not found" description="This technician record may have been removed." />
      </Panel>
    );
  }

  const activeTickets = (tickets.data?.items ?? []).filter((t) => !["RESOLVED", "CLOSED", "CANCELLED"].includes(t.status));

  return (
    <div>
      <Link href="/technicians" className="mb-4 inline-flex items-center gap-1.5 text-[13px] text-[var(--muted)] hover:text-[var(--ink)]">
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to technicians
      </Link>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">{technician.full_name ?? "Unnamed technician"}</h1>
          <p className="mt-1 text-[13px] text-[var(--muted)]">{technician.email}</p>
        </div>
        {technician.is_on_leave ? (
          <Badge tone="default">On leave</Badge>
        ) : (
          <Badge tone={technician.is_available ? "ok" : "default"}>{technician.is_available ? "Available" : "Unavailable"}</Badge>
        )}
      </div>

      {canManage && (
        <Panel className="mt-4 p-4">
          <h2 className="text-[13px] font-semibold">Availability</h2>
          <div className="mt-2 flex flex-wrap gap-2">
            <Button
              variant="secondary"
              disabled={update.isPending}
              onClick={() => update.mutate({ is_available: !technician.is_available })}
            >
              {technician.is_available ? "Mark unavailable" : "Mark available"}
            </Button>
            <Button
              variant="secondary"
              disabled={update.isPending}
              onClick={() => update.mutate({ is_on_leave: !technician.is_on_leave })}
            >
              {technician.is_on_leave ? "Return from leave" : "Mark on leave"}
            </Button>
          </div>
        </Panel>
      )}

      <Panel className="mt-4 p-4">
        <p className="text-[13px] font-semibold">Specialty / task focus</p>
        <p className="mt-1 text-[12px] text-[var(--muted)]">Optional context for whoever assigns tickets manually.</p>
        {canManage ? (
          <div className="mt-3 space-y-2">
            <Textarea
              rows={3}
              placeholder="e.g. Door mechanisms and control panels"
              value={specialtyDraft ?? technician.specialty ?? ""}
              onChange={(e) => setSpecialtyDraft(e.target.value)}
            />
            <Button
              onClick={() => update.mutate({ specialty: specialtyDraft ?? technician.specialty ?? "" })}
              disabled={update.isPending || specialtyDraft === null}
            >
              {update.isPending ? "Saving…" : "Save"}
            </Button>
          </div>
        ) : (
          <p className="mt-2 text-[13px] font-medium">{technician.specialty ?? "—"}</p>
        )}
      </Panel>

      <Panel className="mt-4 p-4">
        <div className="flex items-center justify-between gap-3">
          <p className="text-[13px] font-semibold">Telegram</p>
          {technician.telegram_username && (
            <Badge tone={technician.telegram_linked ? "ok" : "default"}>
              {technician.telegram_linked ? "Linked" : "Not linked yet"}
            </Badge>
          )}
        </div>
        <p className="mt-1 text-[12px] text-[var(--muted)]">
          Assignment notifications and status-update buttons go here once they message the bot —
          it can&apos;t start a chat on its own, so a username alone isn&apos;t enough.
        </p>
        {canManage ? (
          <div className="mt-3 space-y-2">
            <Input
              placeholder="https://t.me/dagemtsehay"
              value={telegramDraft ?? technician.telegram_username ?? ""}
              onChange={(e) => setTelegramDraft(e.target.value)}
            />
            <Button
              onClick={() => update.mutate({ telegram_username: telegramDraft ?? technician.telegram_username ?? "" })}
              disabled={update.isPending || telegramDraft === null}
            >
              {update.isPending ? "Saving…" : "Save"}
            </Button>
          </div>
        ) : (
          <p className="mt-2 text-[13px] font-medium">{technician.telegram_username ?? "—"}</p>
        )}
      </Panel>

      <Panel className="mt-4 overflow-x-auto">
        <div className="border-b border-[var(--line)] px-4 py-2.5 text-[13px] font-semibold">Assigned tickets</div>
        <div className="divide-y divide-[var(--line)]">
          {tickets.isLoading && (
            <div className="p-4">
              <Skeleton className="h-4 w-full" />
            </div>
          )}
          {!tickets.isLoading && activeTickets.length === 0 && (
            <EmptyState title="No active tickets" description="This technician has no open work right now." />
          )}
          {activeTickets.map((ticket) => (
            <Link key={ticket.id} href={`/tickets/${ticket.id}`} className="flex items-center justify-between px-4 py-2.5 hover:bg-[#fafbfc]">
              <div className="min-w-0">
                <p className="truncate text-[13px] font-medium">{ticket.description || ticket.public_number}</p>
                <p className="text-[12px] text-[var(--muted)]">{ticket.public_number}</p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                {ticket.report_type === "EMERGENCY" && <Badge tone="emergency">Emergency</Badge>}
                <Badge tone={statusTone(ticket.status)}>{statusLabel(ticket.status)}</Badge>
              </div>
            </Link>
          ))}
        </div>
      </Panel>
    </div>
  );
}
