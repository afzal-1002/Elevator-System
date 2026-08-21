"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { can, useAuth } from "@/lib/auth";
import { Badge, Button, EmptyState, ErrorState, Input, PageHeader, Panel, Select, Skeleton, Td, Textarea, Th } from "@/components/ui";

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
};

const emptyForm = {
  full_name: "",
  email: "",
  password: "",
  phone: "",
  role: "TECHNICIAN",
  latitude: "",
  longitude: "",
  specialty: "",
};

export default function TechniciansPage() {
  const user = useAuth((s) => s.user);
  const client = useQueryClient();
  const canManage = can(user, "users.manage");
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);

  const query = useQuery({ queryKey: ["technicians"], queryFn: () => api<Technician[]>("/api/v1/admin/technicians") });

  const create = useMutation({
    mutationFn: () =>
      api("/api/v1/admin/staff", {
        method: "POST",
        body: JSON.stringify({
          full_name: form.full_name,
          email: form.email,
          password: form.password,
          phone: form.phone || null,
          role: form.role,
          latitude: form.latitude ? Number(form.latitude) : null,
          longitude: form.longitude ? Number(form.longitude) : null,
          specialty: form.specialty || null,
        }),
      }),
    onSuccess: () => {
      toast.success("Staff account created");
      setForm(emptyForm);
      setOpen(false);
      void client.invalidateQueries({ queryKey: ["technicians"] });
    },
    onError: (error) => toast.error(error instanceof ApiError ? error.message : "Unable to create staff account"),
  });

  const rows = (query.data ?? []).filter((t) => {
    const term = q.trim().toLowerCase();
    if (!term) return true;
    return [t.full_name, t.email, t.specialty].some((field) => field?.toLowerCase().includes(term));
  });

  return (
    <div>
      <PageHeader
        title="Technicians"
        description="The field team. Emergency dispatch always picks the nearest available technician."
        actions={canManage ? <Button onClick={() => setOpen((v) => !v)}>{open ? "Cancel" : "Add staff"}</Button> : undefined}
      />
      {open && canManage && (
        <Panel className="mb-4 p-4">
          <h2 className="text-[13px] font-semibold">New staff account</h2>
          <form
            className="mt-3 grid gap-3 md:grid-cols-2"
            onSubmit={(e) => {
              e.preventDefault();
              create.mutate();
            }}
          >
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Full name
              <Input className="mt-1" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Email
              <Input className="mt-1" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Temporary password
              <Input className="mt-1" type="password" minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Role
              <Select className="mt-1 w-full" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                <option value="TECHNICIAN">Technician</option>
                <option value="ADMIN">Admin</option>
              </Select>
            </label>
            <label className="text-[12px] font-medium text-[var(--muted)]">
              Phone (optional)
              <Input className="mt-1" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </label>
            {form.role === "TECHNICIAN" && (
              <>
                <label className="text-[12px] font-medium text-[var(--muted)]">
                  Home latitude
                  <Input className="mt-1" type="number" step="any" value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} />
                </label>
                <label className="text-[12px] font-medium text-[var(--muted)]">
                  Home longitude
                  <Input className="mt-1" type="number" step="any" value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} />
                </label>
                <label className="text-[12px] font-medium text-[var(--muted)] md:col-span-2">
                  Specialty (optional)
                  <Textarea
                    className="mt-1"
                    placeholder="e.g. Door mechanisms and control panels"
                    value={form.specialty}
                    onChange={(e) => setForm({ ...form, specialty: e.target.value })}
                  />
                </label>
              </>
            )}
            <div>
              <Button type="submit" disabled={create.isPending}>
                {create.isPending ? "Saving…" : "Create account"}
              </Button>
            </div>
          </form>
        </Panel>
      )}
      <div className="mb-3">
        <Input placeholder="Search by name, email, or specialty" className="max-w-sm" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      <Panel className="overflow-x-auto">
        <table className="w-full">
          <thead className="border-b border-[var(--line)] bg-[#f7f9fb]">
            <tr>
              <Th>Name</Th>
              <Th>Email</Th>
              <Th>Specialty</Th>
              <Th>Status</Th>
              <Th>Active tickets</Th>
            </tr>
          </thead>
          <tbody>
            {rows.map((t) => (
              <tr key={t.id} className="border-b border-[var(--line)] last:border-0 hover:bg-[#fafbfc]">
                <Td>
                  <Link href={`/technicians/${t.id}`} className="font-medium text-[var(--accent)]">
                    {t.full_name ?? "Unnamed"}
                  </Link>
                </Td>
                <Td>{t.email}</Td>
                <Td className="max-w-[220px] truncate">{t.specialty ?? "—"}</Td>
                <Td>
                  {t.is_on_leave ? (
                    <Badge tone="default">On leave</Badge>
                  ) : (
                    <Badge tone={t.is_available ? "ok" : "default"}>{t.is_available ? "Available" : "Unavailable"}</Badge>
                  )}
                </Td>
                <Td>{t.active_ticket_count}</Td>
              </tr>
            ))}
          </tbody>
        </table>
        {query.isLoading && (
          <div className="p-4">
            <Skeleton className="h-4 w-full" />
          </div>
        )}
        {!query.isLoading && !query.isError && rows.length === 0 && (
          <EmptyState title={q ? "No technicians match your search" : "No technicians yet"} description={q ? "Try a different name or specialty." : "Add staff to get started."} />
        )}
        {query.isError && (
          <ErrorState description={query.error instanceof ApiError ? query.error.message : "Unable to load technicians."} onRetry={() => void query.refetch()} />
        )}
      </Panel>
    </div>
  );
}
