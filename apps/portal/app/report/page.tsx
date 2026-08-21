"use client";

import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { AlertTriangle, Camera, Wrench } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { trackTicket } from "@/lib/tracking";
import { ISSUE_TYPES } from "@/lib/issue-types";
import type { Building, Elevator, ElevatorLookup, ReportType, TicketDetail } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, Input, Select, Skeleton, Textarea } from "@/components/ui/card";

function ReportForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialType = searchParams.get("type") === "emergency" ? "EMERGENCY" : searchParams.get("type") === "normal" ? "NORMAL" : null;
  const idParam = searchParams.get("id");

  const [reportType, setReportType] = useState<ReportType | null>(initialType as ReportType | null);
  const [buildingId, setBuildingId] = useState("");
  const [elevatorId, setElevatorId] = useState("");
  const [issueType, setIssueType] = useState("");
  const [description, setDescription] = useState("");
  const [phone, setPhone] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [manualOverride, setManualOverride] = useState(false);

  // A QR-code (or manually-typed 4-digit code) scan lands here as
  // /report?id=XXXX — resolve it once and skip the building/elevator
  // picker entirely rather than making someone re-enter what the poster
  // already told us. A bad/expired code just falls back to the picker.
  const codeLookup = useQuery({
    queryKey: ["elevator-code", idParam],
    queryFn: () => api<ElevatorLookup>(`/api/v1/elevators/by-code/${idParam}`),
    enabled: Boolean(idParam) && !manualOverride,
    retry: false,
  });
  const locked = Boolean(idParam) && Boolean(codeLookup.data) && !manualOverride;
  const effectiveBuildingId = locked ? codeLookup.data!.building_id : buildingId;
  const effectiveElevatorId = locked ? codeLookup.data!.elevator_id : elevatorId;

  const buildings = useQuery({ queryKey: ["buildings"], queryFn: () => api<Building[]>("/api/v1/buildings"), enabled: !locked });
  const elevators = useQuery({
    queryKey: ["elevators", buildingId],
    queryFn: () => api<Elevator[]>(`/api/v1/buildings/${buildingId}/elevators`),
    enabled: Boolean(buildingId) && !locked,
  });

  // Reset the elevator choice whenever the building changes — adjusted during
  // render (React's recommended pattern for this) rather than in an effect,
  // since it's plain derived state with nothing external to synchronize with.
  const [lastBuildingId, setLastBuildingId] = useState(buildingId);
  if (buildingId !== lastBuildingId) {
    setLastBuildingId(buildingId);
    setElevatorId("");
  }

  function onFile(next: File | null) {
    setFile(next);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(next ? URL.createObjectURL(next) : null);
  }

  const isEmergency = reportType === "EMERGENCY";

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!reportType) return;
    if (!effectiveBuildingId || !effectiveElevatorId) {
      toast.error("Please choose your building and elevator.");
      return;
    }
    if (reportType === "NORMAL" && (!issueType || description.trim().length < 5)) {
      toast.error("Please choose what's wrong and describe it briefly.");
      return;
    }
    setPending(true);
    try {
      const form = new FormData();
      form.append("building_id", effectiveBuildingId);
      form.append("elevator_id", effectiveElevatorId);
      form.append("report_type", reportType);
      if (reportType === "NORMAL") form.append("issue_type", issueType);
      if (description) form.append("description", description);
      if (phone) form.append("reporter_phone", phone);
      if (file) form.append("images", file);
      const ticket = await api<TicketDetail>("/api/v1/tickets", { method: "POST", body: form });
      trackTicket(ticket.id);
      router.push(`/reports/${ticket.id}`);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Unable to submit your report");
    } finally {
      setPending(false);
    }
  }

  if (!reportType) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold">What&apos;s going on?</h1>
        <button type="button" onClick={() => setReportType("EMERGENCY")} className="block w-full text-left">
          <div className="flex items-center gap-4 rounded-[var(--radius)] bg-gradient-to-br from-[var(--emergency)] to-[var(--emergency-2)] px-6 py-6 text-white shadow-sm">
            <AlertTriangle className="h-8 w-8 shrink-0" />
            <div>
              <p className="text-lg font-bold">Someone is stuck — Emergency</p>
              <p className="mt-0.5 text-[13.5px] text-white/85">We&apos;ll dispatch the nearest technician immediately.</p>
            </div>
          </div>
        </button>
        <button type="button" onClick={() => setReportType("NORMAL")} className="block w-full text-left">
          <div className="flex items-center gap-4 rounded-[var(--radius)] border border-[var(--line)] bg-white px-6 py-6 shadow-sm">
            <Wrench className="h-8 w-8 shrink-0 text-[var(--accent)]" />
            <div>
              <p className="text-lg font-bold">Not urgent — Normal service</p>
              <p className="mt-0.5 text-[13.5px] text-[var(--muted)]">Door issues, lights, noise, inspections…</p>
            </div>
          </div>
        </button>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">{isEmergency ? "Emergency report 🚨" : "Report an issue"}</h1>
        <button type="button" onClick={() => setReportType(null)} className="text-[13px] font-medium text-[var(--muted)] hover:text-[var(--ink)]">
          Change type
        </button>
      </div>
      {isEmergency && (
        <Card className="mt-4 border-[var(--emergency)] bg-[var(--emergency-soft)]">
          <p className="text-[14px] font-semibold text-[var(--emergency-2)]">
            This jumps the queue. Just pick your building and elevator — the nearest technician is sent right away.
          </p>
        </Card>
      )}

      <form className="mt-6 space-y-5" onSubmit={onSubmit}>
        <Card className="space-y-4">
          <p className="text-[15px] font-bold">Where is it?</p>
          {locked && codeLookup.data ? (
            <div className="flex items-center justify-between gap-3 rounded-xl border border-[var(--accent)] bg-[var(--accent-soft)] px-4 py-3">
              <div>
                <p className="text-[14px] font-semibold text-[var(--accent-2)]">{codeLookup.data.building_name}</p>
                <p className="text-[13px] text-[var(--ink)]">{codeLookup.data.building_address}</p>
                <p className="mt-0.5 text-[13px] font-medium">{codeLookup.data.elevator_label}</p>
              </div>
              <button
                type="button"
                className="shrink-0 text-[12.5px] font-medium text-[var(--muted)] underline underline-offset-2"
                onClick={() => setManualOverride(true)}
              >
                Not your elevator?
              </button>
            </div>
          ) : (
            <>
              {idParam && codeLookup.isError && (
                <p className="text-[13px] font-medium text-[var(--emergency-2)]">
                  That code wasn&apos;t recognized — please choose your building and elevator below.
                </p>
              )}
              {idParam && codeLookup.isLoading && <p className="text-[13px] text-[var(--muted)]">Looking up your elevator…</p>}
              <label className="block text-[13px] font-semibold text-[var(--muted)]">
                Building
                <Select value={buildingId} onChange={(e) => setBuildingId(e.target.value)} required disabled={buildings.isLoading}>
                  <option value="">{buildings.isLoading ? "Loading buildings…" : "Choose your building"}</option>
                  {(buildings.data ?? []).map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.name} — {b.address}
                    </option>
                  ))}
                </Select>
              </label>
              <label className="block text-[13px] font-semibold text-[var(--muted)]">
                Elevator
                <Select value={elevatorId} onChange={(e) => setElevatorId(e.target.value)} required disabled={!buildingId || elevators.isLoading}>
                  <option value="">{!buildingId ? "Choose a building first" : elevators.isLoading ? "Loading…" : "Choose the elevator"}</option>
                  {(elevators.data ?? []).map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.label}
                      {e.floor_range ? ` (${e.floor_range})` : ""}
                    </option>
                  ))}
                </Select>
              </label>
            </>
          )}
        </Card>

        {!isEmergency && (
          <Card className="space-y-4">
            <p className="text-[15px] font-bold">What&apos;s wrong?</p>
            <label className="block text-[13px] font-semibold text-[var(--muted)]">
              Issue type
              <Select value={issueType} onChange={(e) => setIssueType(e.target.value)} required>
                <option value="">Choose one</option>
                {ISSUE_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </Select>
            </label>
            <label className="block text-[13px] font-semibold text-[var(--muted)]">
              Tell us more
              <Textarea
                className="min-h-28"
                required
                minLength={5}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="A few words about what's happening"
              />
            </label>
            <label className="flex cursor-pointer items-center gap-3 rounded-xl border-2 border-dashed border-[var(--line)] p-4 text-[13.5px] text-[var(--muted)] hover:border-[var(--accent)] hover:bg-[var(--accent-soft)]">
              <Camera className="h-5 w-5 shrink-0 text-[var(--accent)]" />
              <span>{file ? file.name : "Add a photo (optional)"}</span>
              <input className="hidden" type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => onFile(e.target.files?.[0] ?? null)} />
            </label>
            {preview && <img src={preview} alt="Selected photo" className="max-h-56 w-full rounded-xl border border-[var(--line)] object-cover" />}
          </Card>
        )}

        <Card className="space-y-3">
          <p className="text-[15px] font-bold">Phone number (optional)</p>
          <p className="text-[13px] text-[var(--muted)]">Only if you&apos;d like a callback — never required.</p>
          <Input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+48 ..." />
        </Card>

        <Button type="submit" variant={isEmergency ? "emergency" : "primary"} className="h-12 w-full text-[16px]" disabled={pending}>
          {pending ? "Sending…" : isEmergency ? "Send emergency report" : "Submit report"}
        </Button>
      </form>
    </div>
  );
}

export default function ReportPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64 w-full" />}>
      <ReportForm />
    </Suspense>
  );
}
