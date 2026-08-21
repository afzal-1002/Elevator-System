"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Menu, X } from "lucide-react";
import { can, useAuth } from "@/lib/auth";

const PUBLIC_PATHS = new Set(["/login", "/forgot-password", "/reset-password"]);

type NavItem = { href: string; label: string; perms: string[] };

const sections: { label: string; items: NavItem[] }[] = [
  {
    label: "Operations",
    items: [
      { href: "/dashboard", label: "Dashboard", perms: ["tickets.read_all", "tickets.read_assigned"] },
      { href: "/tickets", label: "Tickets", perms: ["tickets.read_all", "tickets.read_assigned"] },
    ],
  },
  {
    label: "Workforce",
    items: [
      { href: "/buildings", label: "Buildings", perms: ["buildings.manage"] },
      { href: "/technicians", label: "Technicians", perms: ["technicians.manage"] },
    ],
  },
  {
    label: "Administration",
    items: [
      { href: "/audit-logs", label: "Audit log", perms: ["audit.read"] },
      { href: "/settings", label: "Settings", perms: ["settings.manage"] },
    ],
  },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout, loading } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const isPublic = PUBLIC_PATHS.has(pathname);

  useEffect(() => {
    if (!loading && !user && !isPublic) {
      router.replace("/login");
    }
  }, [loading, user, isPublic, router]);

  if (isPublic) return <>{children}</>;

  if (loading || !user) {
    return <div className="flex min-h-screen items-center justify-center text-sm text-[var(--muted)]">Loading session…</div>;
  }

  const allowed = (perms: string[]) => Boolean(user && (user.roles.includes("ADMIN") || perms.some((perm) => can(user, perm))));

  const navContent = (
    <>
      <nav className="flex-1 overflow-y-auto px-2 py-3">
        {sections.map((section) => {
          const items = section.items.filter((item) => allowed(item.perms));
          if (items.length === 0) return null;
          return (
            <div key={section.label} className="mb-4">
              <p className="px-2 pb-1 text-[10px] font-semibold uppercase tracking-wider text-white/40">{section.label}</p>
              {items.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMenuOpen(false)}
                  className={`block rounded px-2 py-1.5 text-[13px] ${pathname.startsWith(item.href) ? "bg-white/12 font-medium" : "text-white/75 hover:bg-white/8 hover:text-white"}`}
                >
                  {item.label}
                </Link>
              ))}
            </div>
          );
        })}
      </nav>
      <div className="border-t border-white/10 px-4 py-3">
        <p className="truncate text-[12px]">{user?.full_name}</p>
        <p className="truncate text-[11px] text-white/50">{user?.roles[0]}</p>
        <button
          className="mt-2 text-[12px] text-white/70 hover:text-white"
          onClick={() => {
            setMenuOpen(false);
            void logout().then(() => router.push("/login"));
          }}
        >
          Sign out
        </button>
      </div>
    </>
  );

  return (
    <div className="flex min-h-screen">
      <header className="fixed inset-x-0 top-0 z-30 flex h-12 items-center justify-between border-b border-[var(--line)] bg-[var(--navy)] px-4 text-white md:hidden">
        <span className="text-[13px] font-semibold">Liftuj Operations</span>
        <button
          type="button"
          aria-label={menuOpen ? "Close menu" : "Open menu"}
          aria-expanded={menuOpen}
          className="rounded p-1.5 hover:bg-white/10"
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </header>

      <aside className="hidden w-60 shrink-0 border-r border-[var(--line)] bg-[var(--navy)] text-white md:flex md:flex-col">
        <div className="border-b border-white/10 px-4 py-4">
          <p className="text-[13px] font-semibold">Liftuj</p>
          <p className="mt-0.5 text-[11px] text-white/55">Operations console</p>
        </div>
        {navContent}
      </aside>

      {menuOpen && (
        <div className="fixed inset-0 z-20 md:hidden">
          <button
            type="button"
            aria-label="Close menu"
            className="absolute inset-0 bg-black/40"
            onClick={() => setMenuOpen(false)}
          />
          <aside className="absolute left-0 top-12 flex h-[calc(100%-3rem)] w-64 flex-col bg-[var(--navy)] text-white">
            {navContent}
          </aside>
        </div>
      )}

      <main className="min-w-0 flex-1 p-4 pt-16 md:p-6 md:pt-6">{loading ? null : children}</main>
    </div>
  );
}
