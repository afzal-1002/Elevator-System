"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Button, Input } from "@/components/ui";

export default function LoginPage() {
  const router = useRouter();
  const refresh = useAuth((s) => s.refresh);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setPending(true);
    try {
      await api("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
      await refresh();
      router.push("/dashboard");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Unable to sign in");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-[440px] flex-col justify-between bg-[var(--navy)] px-10 py-10 text-white lg:flex">
        <div>
          <p className="text-[12px] text-white/55">SERVICE OPERATIONS</p>
          <h1 className="mt-2 text-2xl font-semibold">Liftuj console</h1>
          <p className="mt-3 max-w-sm text-sm text-white/70">
            Restricted staff access for dispatch, technician management, and audit review.
          </p>
        </div>
        <p className="text-[12px] text-white/40">Unauthorized access is prohibited and recorded.</p>
      </aside>
      <div className="flex flex-1 items-center justify-center px-6">
        <form onSubmit={onSubmit} className="w-full max-w-[400px] rounded border border-[var(--line)] bg-white p-7">
          <h1 className="text-lg font-semibold">Staff sign-in</h1>
          <p className="mt-1 text-[13px] text-[var(--muted)]">Use your municipal directory account.</p>
          <label className="mt-6 block text-[12px] font-medium text-[var(--muted)]">
            Email
            <Input className="mt-1" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" />
          </label>
          <label className="mt-4 block text-[12px] font-medium text-[var(--muted)]">
            Password
            <Input className="mt-1" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
          </label>
          <div className="mt-2 flex justify-end">
            <Link href="/forgot-password" className="text-[12px] font-medium text-[var(--accent)]">
              Forgot password?
            </Link>
          </div>
          <Button type="submit" className="mt-4 w-full" disabled={pending}>
            {pending ? "Signing in…" : "Sign in"}
          </Button>
        </form>
      </div>
    </div>
  );
}
