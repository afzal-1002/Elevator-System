export type ReportType = "EMERGENCY" | "NORMAL";

export type Building = {
  id: string;
  name: string;
  address: string;
  co_op_name: string | null;
  latitude: number;
  longitude: number;
  notes: string;
  is_active: boolean;
  elevator_count?: number;
};

export type Elevator = {
  id: string;
  building_id: string;
  label: string;
  floor_range: string | null;
  code: string;
  is_active: boolean;
};

// What a QR-code (or manually-typed 4-digit code) scan on the in-cabin
// poster resolves to — see api/v1/elevators.py::lookup_by_code.
export type ElevatorLookup = {
  elevator_id: string;
  elevator_label: string;
  code: string;
  building_id: string;
  building_name: string;
  building_address: string;
};

export type TicketImage = {
  id: string;
  url: string;
  content_type: string;
  kind: string;
  width: number | null;
  height: number | null;
};

export type TicketEvent = {
  id: string;
  event_type: string;
  old_status: string | null;
  new_status: string | null;
  created_at: string;
  metadata: Record<string, unknown>;
};

export type TicketSummary = {
  id: string;
  public_number: string;
  status: string;
  status_label: string;
  report_type: ReportType;
  issue_type: string | null;
  issue_type_label: string | null;
  description: string;
  building_id: string;
  building_name: string | null;
  elevator_id: string;
  elevator_label: string | null;
  reporter_phone: string | null;
  created_at: string;
};

export type TicketDetail = TicketSummary & {
  images: TicketImage[];
  assigned_technician_id: string | null;
  assigned_technician_name: string | null;
  assigned_at: string | null;
  on_site_at: string | null;
  resolved_at: string | null;
  closed_at: string | null;
  progress_note: string | null;
  rejection_reason: string | null;
  events: TicketEvent[];
};

export type TicketTracking = {
  public_number: string;
  status: string;
  status_label: string;
  report_type: ReportType;
  issue_type_label: string | null;
  building_name: string;
  elevator_label: string;
  technician_first_name: string | null;
  created_at: string;
  assigned_at: string | null;
  on_site_at: string | null;
  resolved_at: string | null;
  timeline: TicketEvent[];
};

export type Page<T> = { items: T[]; total: number; page: number; page_size: number };
