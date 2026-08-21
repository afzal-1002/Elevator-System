"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Home, ListChecks, PlusCircle } from "lucide-react";

const links = [
  { href: "/", label: "Home", icon: Home },
  { href: "/reports", label: "My reports", icon: ListChecks },
];

// Core actions surfaced as a bottom tab bar on mobile, app-style — there's no
// login to gate any of this behind, so every screen is reachable from here.
const tabs = [
  { href: "/", label: "Home", icon: Home },
  { href: "/report", label: "Report", icon: PlusCircle, primary: true },
  { href: "/reports", label: "My reports", icon: ListChecks },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-[var(--line)] bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between px-4">
          <Link href="/" className="flex items-center gap-2.5 text-[15px] font-bold">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--accent)] text-[13px] font-bold text-white">
              L
            </span>
            <span>Liftuj</span>
          </Link>
          <nav className="hidden items-center gap-1 text-[14px] md:flex">
            {links.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className={`rounded-full px-3.5 py-2 font-medium transition ${
                  pathname === link.href
                    ? "bg-[var(--accent-soft)] text-[var(--accent-2)]"
                    : "text-[var(--muted)] hover:bg-[var(--bg)] hover:text-[var(--ink)]"
                }`}
              >
                {link.label}
              </Link>
            ))}
          </nav>
          <Link href="/report">
            <span className="hidden items-center gap-1.5 rounded-full bg-[var(--emergency)] px-3.5 py-2 text-[13px] font-semibold text-white transition hover:bg-[var(--emergency-2)] md:inline-flex">
              Report an issue
            </span>
          </Link>
        </div>
      </header>
      <main className="mx-auto max-w-3xl px-4 py-6 pb-24 md:pb-6">{children}</main>

      <nav className="fixed inset-x-0 bottom-0 z-20 flex items-stretch justify-around border-t border-[var(--line)] bg-white/95 backdrop-blur px-1 pb-[env(safe-area-inset-bottom)] md:hidden">
        {tabs.map((tab) => {
          const active = pathname === tab.href;
          const Icon = tab.icon;
          if (tab.primary) {
            return (
              <Link key={tab.href} href={tab.href} className="flex flex-1 flex-col items-center justify-center py-2">
                <span className="flex h-11 w-11 -translate-y-3 items-center justify-center rounded-full bg-[var(--emergency)] text-white shadow-md shadow-red-900/30">
                  <Icon className="h-6 w-6" />
                </span>
                <span className="-mt-2 text-[11px] font-medium text-[var(--emergency-2)]">{tab.label}</span>
              </Link>
            );
          }
          return (
            <Link
              key={tab.href}
              href={tab.href}
              className={`flex flex-1 flex-col items-center justify-center gap-0.5 py-2.5 text-[11px] font-medium ${
                active ? "text-[var(--accent)]" : "text-[var(--muted)]"
              }`}
            >
              <Icon className="h-5 w-5" />
              {tab.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
