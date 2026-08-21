import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/api";

export function Button({
  className,
  variant = "primary",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" | "danger" }) {
  const styles = {
    primary: "bg-[var(--navy)] text-white hover:bg-[var(--accent-2)]",
    secondary: "border border-[var(--line)] bg-white hover:bg-[#f7f9fb]",
    ghost: "text-[var(--muted)] hover:bg-black/[0.04]",
    danger: "bg-[var(--danger)] text-white",
  };
  return (
    <button
      className={cn(
        "inline-flex h-9 items-center justify-center gap-2 rounded px-3.5 text-[13px] font-medium disabled:opacity-50",
        styles[variant],
        className,
      )}
      {...props}
    />
  );
}

export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn("h-9 w-full rounded border border-[var(--line)] bg-white px-3 text-sm outline-none focus:border-[var(--accent)]", className)}
      {...props}
    />
  );
}

export function Select({ className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn("h-9 rounded border border-[var(--line)] bg-white px-2 text-sm outline-none focus:border-[var(--accent)]", className)}
      {...props}
    />
  );
}

export function Textarea({ className, ...props }: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn("w-full rounded border border-[var(--line)] bg-white px-3 py-2 text-sm outline-none focus:border-[var(--accent)]", className)}
      {...props}
    />
  );
}

export function Panel({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <section className={cn("rounded border border-[var(--line)] bg-white", className)} {...props} />;
}

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: React.ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-xl font-semibold">{title}</h1>
        {description && <p className="mt-1 text-[13px] text-[var(--muted)]">{description}</p>}
      </div>
      {actions}
    </div>
  );
}

export function Th({ children, className }: { children: React.ReactNode; className?: string }) {
  return <th className={cn("px-3 py-2 text-left text-[11px] font-semibold uppercase tracking-wide text-[var(--muted)]", className)}>{children}</th>;
}

export function Td({ children, className }: { children: React.ReactNode; className?: string }) {
  return <td className={cn("px-3 py-2.5 text-[13px]", className)}>{children}</td>;
}

export function Badge({
  children,
  tone = "default",
}: {
  children: React.ReactNode;
  tone?: "default" | "ok" | "warn" | "bad" | "emergency";
}) {
  const map = {
    default: "bg-[#eef2f6] text-[#334155]",
    ok: "bg-[#e6f4ee] text-[#1b5e46]",
    warn: "bg-[#f7efd9] text-[#7a5b12]",
    bad: "bg-[#f8e8e8] text-[#8a1f1f]",
    emergency: "bg-[var(--emergency-soft)] text-[var(--emergency)]",
  };
  return <span className={`inline-flex rounded px-1.5 py-0.5 text-[11px] font-medium uppercase tracking-wide ${map[tone]}`}>{children}</span>;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded bg-black/[0.06]", className)} />;
}

export function TableSkeleton({ rows = 5, cols = 4 }: { rows?: number; cols?: number }) {
  return (
    <>
      {Array.from({ length: rows }).map((_, r) => (
        <tr key={r} className="border-b border-[var(--line)] last:border-0">
          {Array.from({ length: cols }).map((__, c) => (
            <Td key={c}>
              <Skeleton className="h-4 w-full max-w-[160px]" />
            </Td>
          ))}
        </tr>
      ))}
    </>
  );
}

export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-1 px-6 py-12 text-center">
      <p className="text-[13px] font-medium text-[var(--ink)]">{title}</p>
      {description && <p className="max-w-sm text-[12px] text-[var(--muted)]">{description}</p>}
    </div>
  );
}

export function ErrorState({ description, onRetry }: { description?: string; onRetry?: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
      <p className="text-[13px] font-medium text-[var(--danger)]">Something went wrong</p>
      {description && <p className="max-w-sm text-[12px] text-[var(--muted)]">{description}</p>}
      {onRetry && (
        <Button variant="secondary" className="mt-1" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
