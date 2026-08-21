"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { useParams } from "next/navigation";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError, fileUrl } from "@/lib/api";
import { can, useAuth } from "@/lib/auth";
import { statusLabel, statusTone, ticketActions } from "@/lib/status";
import { Badge, Button, ErrorState, Panel, Select, Skeleton, Textarea } from "@/components/ui";

type Ticket = {
  id: string;
  public_number: string;
  description: string;
  status: string;
  report_type: string;
  issue_type_label: string | null;
  building_name: string | null;
  elevator_label: string | null;
  reporter_phone: string | null;
  assigned_technician_id: string | null;
  assigned_technician_name: string | null;
  rejection_reason: string | null;
  images?: { url: string }[];
  events?: { id: string; event_type: string; created_at: string }[];
  created_at: string;
};

type Technician = { id: string; full_name: string | null };

export default function TicketDetailPage() {
  const params = useParams<{ id: string }>();
  const user = useAuth((s) => s.user);
  const client = useQueryClient();
  const query = useQuery({ queryKey: ["ticket", params.id], queryFn: () => api<Ticket>(`/api/v1/tickets/${params.id}`) });
  const technicians = useQuery({
    queryKey: ["technicians"],
    queryFn: () => api<Technician[]>("/api/v1/admin/technicians"),
    enabled: can(user, "tickets.assign"),
  });

  const [resolveNote, setResolveNote] = useState("");
  const [cancelReason, setCancelReason] = useState("");
  const [showCancel, setShowCancel] = useState(false);

  function invalidate() {
    void client.invalidateQueries({ queryKey: ["ticket", params.id] });
  }

  const assign = useMutation({
    mutationFn: (technician_id: string) => api(`/api/v1/tickets/${params.id}/assign`, { method: "POST", body: JSON.stringify({ technician_id }) }),
    onSuccess: () => {
      toast.success("Technician assigned");
      invalidate();
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to assign technician."),
  });

  const onSite = useMutation({
    mutationFn: () => api(`/api/v1/tickets/${params.id}/on-site`, { method: "POST" }),
    onSuccess: () => {
      toast.success("Marked as on site");
      invalidate();
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to update this ticket."),
  });

  const resolve = useMutation({
    mutationFn: (note: string) => api(`/api/v1/tickets/${params.id}/resolve`, { method: "POST", body: JSON.stringify({ note: note || null }) }),
    onSuccess: () => {
      toast.success("Ticket resolved");
      setResolveNote("");
      invalidate();
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to resolve this ticket."),
  });

  const cancel = useMutation({
    mutationFn: (reason: string) => api(`/api/v1/tickets/${params.id}/cancel`, { method: "POST", body: JSON.stringify({ reason }) }),
    onSuccess: () => {
      toast.success("Ticket cancelled");
      setShowCancel(false);
      setCancelReason("");
      invalidate();
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to cancel this ticket."),
  });

  const close = useMutation({
    mutationFn: () => api(`/api/v1/tickets/${params.id}/close`, { method: "POST" }),
    onSuccess: () => {
      toast.success("Ticket closed");
      invalidate();
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to close this ticket."),
  });

  if (query.isLoading) {
    return (
      <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr),320px]">
        <div className="space-y-4">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-8 w-96" />
          <Skeleton className="h-40 w-full" />
        </div>
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (query.isError || !query.data) {
    return (
      <Panel>
        <ErrorState description={query.error instanceof ApiError ? query.error.message : "This ticket could not be loaded."} onRetry={() => void query.refetch()} />
      </Panel>
    );
  }

  const ticket = query.data;
  const isEmergency = ticket.report_type === "EMERGENCY";

  return (
    <div>
      <Link href="/tickets" className="mb-4 inline-flex items-center gap-1.5 text-[13px] text-[var(--muted)] hover:text-[var(--ink)]">
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to tickets
      </Link>
      <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr),320px]">
        <div className="space-y-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <p className="text-[12px] text-[var(--muted)]">{ticket.public_number}</p>
              <Badge tone={statusTone(ticket.status)}>{statusLabel(ticket.status)}</Badge>
              {isEmergency && <Badge tone="emergency">Emergency</Badge>}
            </div>
            <h1 className="mt-1 text-xl font-semibold">
              {ticket.building_name} · {ticket.elevator_label}
            </h1>
            {ticket.issue_type_label && <p className="mt-0.5 text-[13px] text-[var(--muted)]">{ticket.issue_type_label}</p>}
          </div>

          {ticket.status === "CANCELLED" && ticket.rejection_reason && (
            <Panel className="border-[var(--danger)] p-4">
              <p className="text-[13px] font-medium">Cancelled</p>
              <p className="mt-1 text-[13px] text-[var(--muted)]">{ticket.rejection_reason}</p>
            </Panel>
          )}

          <Panel className="space-y-3 p-4">
            <p className="text-[13px] leading-relaxed">{ticket.description || "No description provided."}</p>
            {ticket.reporter_phone && (
              <p className="border-t border-[var(--line)] pt-3 text-[13px] text-[var(--muted)]">
                Callback number: <span className="font-medium text-[var(--ink)]">{ticket.reporter_phone}</span>
              </p>
            )}
          </Panel>

          {ticket.images && ticket.images.length > 0 && (
            <div className={ticket.images.length > 1 ? "grid grid-cols-2 gap-2" : ""}>
              {ticket.images.map((image, index) => (
                <img key={index} src={fileUrl(image.url)} alt={`Reported photo ${index + 1}`} className="w-full rounded border border-[var(--line)] object-cover" />
              ))}
            </div>
          )}

          {can(user, "tickets.update_assigned") && ticketActions.canMarkOnSite(ticket.status) && (
            <div className="border-t border-[var(--line)] pt-4">
              <Button disabled={onSite.isPending} onClick={() => onSite.mutate()}>
                {onSite.isPending ? "Saving…" : "Mark technician on site"}
              </Button>
            </div>
          )}

          {can(user, "tickets.update_assigned") && ticketActions.canResolve(ticket.status) && (
            <div className="border-t border-[var(--line)] pt-4">
              <h2 className="text-[13px] font-semibold">Resolve this ticket</h2>
              <Textarea
                className="mt-2"
                placeholder="Note (optional)"
                value={resolveNote}
                onChange={(e) => setResolveNote(e.target.value)}
              />
              <Button className="mt-2" disabled={resolve.isPending} onClick={() => resolve.mutate(resolveNote)}>
                {resolve.isPending ? "Saving…" : "Mark resolved"}
              </Button>
            </div>
          )}

          {can(user, "tickets.manage") && ticketActions.canClose(ticket.status) && (
            <div className="border-t border-[var(--line)] pt-4">
              <Button variant="secondary" disabled={close.isPending} onClick={() => close.mutate()}>
                {close.isPending ? "Closing…" : "Close ticket"}
              </Button>
            </div>
          )}

          {can(user, "tickets.manage") && ticketActions.canCancel(ticket.status) && (
            <div className="border-t border-[var(--line)] pt-4">
              {!showCancel ? (
                <Button variant="danger" onClick={() => setShowCancel(true)}>
                  Cancel report
                </Button>
              ) : (
                <form
                  className="space-y-2 rounded border border-[var(--line)] bg-[#f7f9fb] p-3"
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (!cancelReason.trim()) {
                      toast.error("Enter a reason for cancelling this report.");
                      return;
                    }
                    cancel.mutate(cancelReason.trim());
                  }}
                >
                  <Textarea placeholder="Reason (e.g. false alarm, duplicate)" value={cancelReason} onChange={(e) => setCancelReason(e.target.value)} />
                  <div className="flex gap-2">
                    <Button type="submit" variant="danger" disabled={cancel.isPending}>
                      {cancel.isPending ? "Saving…" : "Confirm cancellation"}
                    </Button>
                    <Button type="button" variant="ghost" onClick={() => setShowCancel(false)}>
                      Never mind
                    </Button>
                  </div>
                </form>
              )}
            </div>
          )}
        </div>

        <aside className="space-y-3 rounded border border-[var(--line)] bg-white p-4">
          <Row label="Type" value={isEmergency ? "Emergency" : "Normal"} />
          <Row label="Assigned technician" value={ticket.assigned_technician_name} />
          <Row label="Reported" value={new Date(ticket.created_at).toLocaleString()} />

          {can(user, "tickets.assign") && ticketActions.canAssign(ticket.status) && (
            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wide text-[var(--muted)]" htmlFor="assign-tech">
                {ticket.assigned_technician_name ? "Reassign technician" : "Assign technician"}
              </label>
              <Select
                id="assign-tech"
                className="mt-1.5 w-full"
                defaultValue=""
                disabled={assign.isPending}
                onChange={(e) => {
                  if (e.target.value) assign.mutate(e.target.value);
                  e.target.value = "";
                }}
              >
                <option value="" disabled>
                  {assign.isPending ? "Assigning…" : "Select a technician"}
                </option>
                {(technicians.data ?? []).map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.full_name}
                  </option>
                ))}
              </Select>
            </div>
          )}

          <div className="border-t border-[var(--line)] pt-3">
            <h2 className="text-[11px] font-semibold uppercase tracking-wide text-[var(--muted)]">Timeline</h2>
            <ol className="mt-2 space-y-2 text-[13px]">
              {(ticket.events ?? []).length === 0 && <li className="text-[var(--muted)]">No activity recorded yet.</li>}
              {(ticket.events ?? []).map((event) => (
                <li key={event.id} className="flex justify-between gap-2">
                  <span>{event.event_type.replaceAll("_", " ")}</span>
                  <span className="shrink-0 text-[var(--muted)]">{new Date(event.created_at).toLocaleTimeString()}</span>
                </li>
              ))}
            </ol>
          </div>
        </aside>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value?: string | null }) {
  if (!value) return null;
  return (
    <div>
      <p className="text-[11px] font-semibold uppercase tracking-wide text-[var(--muted)]">{label}</p>
      <p className="mt-0.5 text-[13px] font-medium">{value}</p>
    </div>
  );
}
