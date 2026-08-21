import { AlertTriangle, Inbox } from "lucide-react";
import { cn } from "@/lib/api";

export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-[var(--radius)] border border-[var(--line)] bg-[var(--card)] p-5 shadow-sm shadow-slate-900/[0.03]",
        className,
      )}
      {...props}
    />
  );
}

export function Input(props: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className="mt-1.5 h-11 w-full rounded-xl border border-[var(--line)] bg-white px-3.5 text-[15px] text-[var(--ink)] outline-none transition placeholder:text-[var(--muted)] focus:border-[var(--accent)] focus:ring-4 focus:ring-[var(--accent-soft)] disabled:bg-[var(--bg)] disabled:text-[var(--muted)]"
      {...props}
    />
  );
}

export function Select(props: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className="mt-1.5 h-11 w-full rounded-xl border border-[var(--line)] bg-white px-3.5 text-[15px] text-[var(--ink)] outline-none transition focus:border-[var(--accent)] focus:ring-4 focus:ring-[var(--accent-soft)] disabled:bg-[var(--bg)] disabled:text-[var(--muted)]"
      {...props}
    />
  );
}

export function Textarea(props: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className="mt-1.5 w-full rounded-xl border border-[var(--line)] bg-white px-3.5 py-3 text-[15px] text-[var(--ink)] outline-none transition placeholder:text-[var(--muted)] focus:border-[var(--accent)] focus:ring-4 focus:ring-[var(--accent-soft)] disabled:bg-[var(--bg)] disabled:text-[var(--muted)]"
      {...props}
    />
  );
}

export function Badge({
  children,
  tone = "default",
}: {
  children: React.ReactNode;
  tone?: "default" | "ok" | "warn" | "bad" | "emergency";
}) {
  const map = {
    default: "bg-[var(--accent-soft)] text-[var(--accent-2)]",
    ok: "bg-[var(--ok-soft)] text-[var(--ok)]",
    warn: "bg-[var(--warn-soft)] text-[var(--warn)]",
    bad: "bg-[var(--danger-soft)] text-[var(--danger)]",
    emergency: "bg-[var(--emergency-soft)] text-[var(--emergency-2)]",
  };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide ${map[tone]}`}>
      {children}
    </span>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-xl bg-black/[0.06]", className)} />;
}

export function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-[13px] font-semibold text-[var(--ink)]">
      {label}
      {children}
    </label>
  );
}

export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
      <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[var(--accent-soft)] text-[var(--accent)]">
        <Inbox className="h-5 w-5" />
      </div>
      <p className="text-[15px] font-semibold text-[var(--ink)]">{title}</p>
      {description && <p className="max-w-sm text-[14px] text-[var(--muted)]">{description}</p>}
    </div>
  );
}

export function ErrorState({ description, onRetry }: { description?: string; onRetry?: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
      <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[var(--danger-soft)] text-[var(--danger)]">
        <AlertTriangle className="h-5 w-5" />
      </div>
      <p className="text-[15px] font-semibold text-[var(--danger)]">Something went wrong</p>
      {description && <p className="max-w-sm text-[14px] text-[var(--muted)]">{description}</p>}
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-1 inline-flex h-10 items-center rounded-xl border border-[var(--line)] bg-white px-4 text-[14px] font-semibold hover:bg-[var(--accent-soft)]"
        >
          Try again
        </button>
      )}
    </div>
  );
}
