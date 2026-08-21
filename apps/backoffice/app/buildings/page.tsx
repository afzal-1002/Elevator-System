"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { can, useAuth } from "@/lib/auth";
import { Button, EmptyState, ErrorState, Input, PageHeader, Panel, Skeleton, Td, Textarea, Th } from "@/components/ui";

type Building = {
  id: string;
  name: string;
  address: string;
  co_op_name: string | null;
  latitude: number;
  longitude: number;
  is_active: boolean;
  elevator_count: number;
};

export default function BuildingsPage() {
  const user = useAuth((s) => s.user);
  const client = useQueryClient();
  const canManage = can(user, "buildings.manage");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: "", address: "", co_op_name: "", latitude: "", longitude: "", notes: "" });

  const query = useQuery({ queryKey: ["buildings"], queryFn: () => api<Building[]>("/api/v1/admin/buildings") });

  const create = useMutation({
    mutationFn: () =>
      api("/api/v1/admin/buildings", {
        method: "POST",
        body: JSON.stringify({
          name: form.name,
          address: form.address,
          co_op_name: form.co_op_name || null,
          latitude: Number(form.latitude),
          longitude: Number(form.longitude),
          notes: form.notes,
        }),
      }),
    onSuccess: () => {
      toast.success("Building added");
      setForm({ name: "", address: "", co_op_name: "", latitude: "", longitude: "", notes: "" });
      setOpen(false);
      void client.invalidateQueries({ queryKey: ["buildings"] });
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to add building"),
  });

  return (
    <div>
      <PageHeader
        title="Buildings"
        description="Housing co-op buildings the team services. Residents can only report against a building on this list."
        actions={canManage ? <Button onClick={() => setOpen((v) => !v)}>{open ? "Cancel" : "Add building"}</Button> : undefined}
      />
      {open && canManage && (
        <Panel className="mb-4 p-4">
          <h2 className="text-[13px] font-semibold">New building</h2>
          <form
            className="mt-3 grid gap-3 md:grid-cols-2"
            onSubmit={(e) => {
              e.preventDefault();
              create.mutate();
            }}
          >
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Building name
              <Input className="mt-1" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Co-op name (optional)
              <Input className="mt-1" value={form.co_op_name} onChange={(e) => setForm({ ...form, co_op_name: e.target.value })} />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)] md:col-span-2">
              Address
              <Input className="mt-1" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} required />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Latitude
              <Input className="mt-1" type="number" step="any" value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} required />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Longitude
              <Input className="mt-1" type="number" step="any" value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} required />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)] md:col-span-2">
              Notes (optional)
              <Textarea className="mt-1" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            </label>
            <div>
              <Button type="submit" disabled={create.isPending}>
                {create.isPending ? "Saving…" : "Create building"}
              </Button>
            </div>
          </form>
        </Panel>
      )}
      <Panel className="overflow-x-auto">
        <table className="w-full">
          <thead className="border-b border-[var(--line)] bg-[#f7f9fb]">
            <tr>
              <Th>Building</Th>
              <Th>Co-op</Th>
              <Th>Address</Th>
              <Th>Elevators</Th>
              <Th>Status</Th>
            </tr>
          </thead>
          <tbody>
            {(query.data ?? []).map((b) => (
              <tr key={b.id} className="border-b border-[var(--line)] last:border-0 hover:bg-[#fafbfc]">
                <Td>
                  <Link href={`/buildings/${b.id}`} className="font-medium text-[var(--accent)]">
                    {b.name}
                  </Link>
                </Td>
                <Td>{b.co_op_name ?? "—"}</Td>
                <Td>{b.address}</Td>
                <Td>{b.elevator_count}</Td>
                <Td>{b.is_active ? "Active" : "Inactive"}</Td>
              </tr>
            ))}
          </tbody>
        </table>
        {query.isLoading && (
          <div className="p-4">
            <Skeleton className="h-4 w-full" />
          </div>
        )}
        {!query.isLoading && !query.isError && (query.data ?? []).length === 0 && (
          <EmptyState title="No buildings yet" description="Add a building so residents can select it when reporting an issue." />
        )}
        {query.isError && (
          <ErrorState description={query.error instanceof ApiError ? query.error.message : "Unable to load buildings."} onRetry={() => void query.refetch()} />
        )}
      </Panel>
    </div>
  );
}
