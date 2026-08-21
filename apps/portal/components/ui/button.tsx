import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/api";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger" | "emergency";
};

export function Button({ className, variant = "primary", ...props }: Props) {
  const styles = {
    primary: "bg-[var(--accent)] text-white shadow-sm shadow-blue-900/20 hover:bg-[var(--accent-2)]",
    secondary: "bg-white text-[var(--ink)] border border-[var(--line)] hover:border-[var(--accent)]/40 hover:bg-[var(--accent-soft)]",
    ghost: "bg-transparent text-[var(--muted)] hover:bg-black/[0.04] hover:text-[var(--ink)]",
    danger: "bg-[var(--danger)] text-white hover:brightness-95",
    emergency: "bg-[var(--emergency)] text-white shadow-sm shadow-red-900/25 hover:bg-[var(--emergency-2)]",
  } as const;
  return (
    <button
      className={cn(
        "inline-flex h-11 items-center justify-center gap-2 rounded-xl px-4 text-[14px] font-semibold tracking-tight transition active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50",
        styles[variant],
        className,
      )}
      {...props}
    />
  );
}
