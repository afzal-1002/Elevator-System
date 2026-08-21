"use client";

import Link from "next/link";
import { ArrowLeft, Download } from "lucide-react";
import { useParams } from "next/navigation";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { API_URL, api, ApiError } from "@/lib/api";
import { can, useAuth } from "@/lib/auth";
import { LocationMap } from "@/components/google-maps";
import { Badge, Button, EmptyState, ErrorState, Input, PageHeader, Panel, Select, Skeleton, Td, Th } from "@/components/ui";

type Elevator = { id: string; label: string; floor_range: string | null; code: string; is_active: boolean };
type BuildingTechnician = { technician_id: string; full_name: string | null; email: string | null };
type Building = {
  id: string;
  name: string;
  address: string;
  co_op_name: string | null;
  latitude: number;
  longitude: number;
  notes: string;
  is_active: boolean;
  elevators: Elevator[];
  technicians: BuildingTechnician[];
};
type Technician = { id: string; full_name: string | null; email: string | null };

export default function BuildingDetailPage() {
  const params = useParams<{ id: string }>();
  const user = useAuth((s) => s.user);
  const client = useQueryClient();
  const canManage = can(user, "buildings.manage");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ label: "", floor_range: "" });
  const [selectedTechnicianId, setSelectedTechnicianId] = useState("");

  const query = useQuery({ queryKey: ["building", params.id], queryFn: () => api<Building>(`/api/v1/admin/buildings/${params.id}`) });
  const technicians = useQuery({
    queryKey: ["technicians"],
    queryFn: () => api<Technician[]>("/api/v1/admin/technicians"),
    enabled: canManage,
  });

  const addElevator = useMutation({
    mutationFn: () =>
      api(`/api/v1/admin/buildings/${params.id}/elevators`, {
        method: "POST",
        body: JSON.stringify({ label: form.label, floor_range: form.floor_range || null }),
      }),
    onSuccess: () => {
      toast.success("Elevator added");
      setForm({ label: "", floor_range: "" });
      setOpen(false);
      void client.invalidateQueries({ queryKey: ["building", params.id] });
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to add elevator"),
  });

  const toggleElevator = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) =>
      api(`/api/v1/admin/elevators/${id}`, { method: "PATCH", body: JSON.stringify({ is_active }) }),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["building", params.id] }),
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to update elevator"),
  });

  const toggleBuilding = useMutation({
    mutationFn: (is_active: boolean) =>
      api(`/api/v1/admin/buildings/${params.id}`, { method: "PATCH", body: JSON.stringify({ is_active }) }),
    onSuccess: () => {
      toast.success("Building updated");
      void client.invalidateQueries({ queryKey: ["building", params.id] });
      void client.invalidateQueries({ queryKey: ["buildings"] });
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to update building"),
  });

  const assignTechnician = useMutation({
    mutationFn: (technician_id: string) =>
      api(`/api/v1/admin/buildings/${params.id}/technicians`, {
        method: "POST",
        body: JSON.stringify({ technician_id }),
      }),
    onSuccess: () => {
      toast.success("Technician assigned — tickets for this building go to them first");
      setSelectedTechnicianId("");
      void client.invalidateQueries({ queryKey: ["building", params.id] });
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to assign technician"),
  });

  const unassignTechnician = useMutation({
    mutationFn: (technicianId: string) =>
      api(`/api/v1/admin/buildings/${params.id}/technicians/${technicianId}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success("Technician removed from this building");
      void client.invalidateQueries({ queryKey: ["building", params.id] });
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to remove technician"),
  });

  if (query.isLoading) {
    return (
      <div>
        <Skeleton className="h-8 w-64" />
        <Skeleton className="mt-4 h-40 w-full" />
      </div>
    );
  }

  if (query.isError || !query.data) {
    return (
      <Panel>
        <ErrorState description={query.error instanceof ApiError ? query.error.message : "This building could not be loaded."} onRetry={() => void query.refetch()} />
      </Panel>
    );
  }

  const building = query.data;

  return (
    <div>
      <Link href="/buildings" className="mb-4 inline-flex items-center gap-1.5 text-[13px] text-[var(--muted)] hover:text-[var(--ink)]">
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to buildings
      </Link>
      <PageHeader
        title={building.name}
        description={`${building.co_op_name ? building.co_op_name + " · " : ""}${building.address}`}
        actions={
          canManage ? (
            <div className="flex items-center gap-2">
              <a
                href={`${API_URL}/api/v1/admin/buildings/${params.id}/poster.pdf`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full border border-[var(--line)] bg-white px-3.5 py-2 text-[13px] font-medium text-[var(--ink)] transition hover:bg-[var(--bg)]"
              >
                <Download className="h-3.5 w-3.5" />
                Download QR poster
              </a>
              <Button variant="secondary" onClick={() => toggleBuilding.mutate(!building.is_active)} disabled={toggleBuilding.isPending}>
                {building.is_active ? "Mark inactive" : "Mark active"}
              </Button>
            </div>
          ) : undefined
        }
      />

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr),320px]">
        <div>
          {canManage && (
            <div className="mb-3">
              <Button onClick={() => setOpen((v) => !v)}>{open ? "Cancel" : "Add elevator"}</Button>
            </div>
          )}
          {open && canManage && (
            <Panel className="mb-4 p-4">
              <h2 className="text-[13px] font-semibold">New elevator</h2>
              <form
                className="mt-3 grid gap-3 md:grid-cols-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  addElevator.mutate();
                }}
              >
                <label className="text-[12px] font-medium text-[var(--muted)]">
                  Label
                  <Input className="mt-1" placeholder="Elevator A" value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} required />
                </label>
                <label className="text-[12px] font-medium text-[var(--muted)]">
                  Floor range (optional)
                  <Input className="mt-1" placeholder="G-12" value={form.floor_range} onChange={(e) => setForm({ ...form, floor_range: e.target.value })} />
                </label>
                <div>
                  <Button type="submit" disabled={addElevator.isPending}>
                    {addElevator.isPending ? "Saving…" : "Add elevator"}
                  </Button>
                </div>
              </form>
            </Panel>
          )}
          <Panel className="overflow-x-auto">
            <table className="w-full">
              <thead className="border-b border-[var(--line)] bg-[#f7f9fb]">
                <tr>
                  <Th>Elevator</Th>
                  <Th>Code</Th>
                  <Th>Floor range</Th>
                  <Th>Status</Th>
                  {canManage && <Th>​</Th>}
                </tr>
              </thead>
              <tbody>
                {building.elevators.map((e) => (
                  <tr key={e.id} className="border-b border-[var(--line)] last:border-0">
                    <Td className="font-medium">{e.label}</Td>
                    <Td className="font-mono tracking-widest">{e.code}</Td>
                    <Td>{e.floor_range ?? "—"}</Td>
                    <Td>
                      <Badge tone={e.is_active ? "ok" : "default"}>{e.is_active ? "Active" : "Inactive"}</Badge>
                    </Td>
                    {canManage && (
                      <Td>
                        <button
                          type="button"
                          className="text-[12px] font-medium text-[var(--accent)]"
                          onClick={() => toggleElevator.mutate({ id: e.id, is_active: !e.is_active })}
                        >
                          {e.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </Td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
            {building.elevators.length === 0 && (
              <EmptyState title="No elevators yet" description="Add at least one elevator so residents can report an issue in this building." />
            )}
          </Panel>
        </div>
        <div className="space-y-4">
          <Panel className="overflow-hidden">
            <LocationMap latitude={building.latitude} longitude={building.longitude} />
          </Panel>
          <Panel className="p-4">
            <h2 className="text-[13px] font-semibold">Dedicated technicians</h2>
            <p className="mt-1 text-[12px] text-[var(--muted)]">
              New tickets for this building go straight to whoever&apos;s here first, if they&apos;re available — otherwise they fall back to the general pool.
            </p>
            <ul className="mt-3 space-y-2">
              {building.technicians.map((t) => (
                <li key={t.technician_id} className="flex items-center justify-between gap-2 rounded-lg border border-[var(--line)] px-3 py-2">
                  <div className="min-w-0">
                    <p className="truncate text-[13px] font-medium">{t.full_name ?? "Unnamed"}</p>
                    <p className="truncate text-[11px] text-[var(--muted)]">{t.email}</p>
                  </div>
                  {canManage && (
                    <button
                      type="button"
                      className="shrink-0 text-[12px] font-medium text-[var(--emergency)]"
                      onClick={() => unassignTechnician.mutate(t.technician_id)}
                      disabled={unassignTechnician.isPending}
                    >
                      Remove
                    </button>
                  )}
                </li>
              ))}
            </ul>
            {building.technicians.length === 0 && <p className="mt-2 text-[12px] text-[var(--muted)]">None assigned yet.</p>}
            {canManage && (
              <form
                className="mt-3 flex items-center gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (selectedTechnicianId) assignTechnician.mutate(selectedTechnicianId);
                }}
              >
                <Select
                  className="flex-1"
                  value={selectedTechnicianId}
                  onChange={(e) => setSelectedTechnicianId(e.target.value)}
                  disabled={technicians.isLoading}
                >
                  <option value="">{technicians.isLoading ? "Loading…" : "Choose a technician"}</option>
                  {(technicians.data ?? [])
                    .filter((t) => !building.technicians.some((bt) => bt.technician_id === t.id))
                    .map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.full_name ?? t.email ?? t.id}
                      </option>
                    ))}
                </Select>
                <Button type="submit" variant="secondary" disabled={!selectedTechnicianId || assignTechnician.isPending}>
                  Assign
                </Button>
              </form>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
