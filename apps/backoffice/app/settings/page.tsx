import { PageHeader, Panel } from "@/components/ui";

const SECTIONS = [
  {
    title: "Dispatch",
    description: "How a new report picks a technician. No AI is involved — this is a plain nearest/least-busy rule.",
    rows: [
      { label: "Emergency reports", value: "Nearest available technician, regardless of current workload — jumps the queue." },
      { label: "Normal reports", value: "Least-busy available technician, then nearest as a tiebreaker." },
      { label: "No technician available", value: "Ticket is QUEUED for manual assignment from the Tickets page." },
    ],
  },
  {
    title: "Reporting",
    description: "How residents submit a report on the portal — no account required.",
    rows: [
      { label: "Identity", value: "Anonymous. An optional phone number can be left for a callback." },
      { label: "Tracking", value: "The ticket's own id is the tracking link — no login needed to check status." },
    ],
  },
];

export default function SettingsPage() {
  return (
    <div>
      <PageHeader title="Settings" description="Platform configuration. These are fixed behaviors, not editable here." />
      <div className="space-y-4">
        {SECTIONS.map((section) => (
          <Panel key={section.title} className="p-4">
            <h2 className="text-[13px] font-semibold">{section.title}</h2>
            <p className="mt-1 text-[13px] text-[var(--muted)]">{section.description}</p>
            <dl className="mt-3 space-y-1.5 border-t border-[var(--line)] pt-3">
              {section.rows.map((row) => (
                <div key={row.label} className="flex flex-wrap justify-between gap-2 text-[12px]">
                  <dt className="text-[var(--muted)]">{row.label}</dt>
                  <dd className="max-w-[60%] text-right font-medium">{row.value}</dd>
                </div>
              ))}
            </dl>
          </Panel>
        ))}
      </div>
    </div>
  );
}
