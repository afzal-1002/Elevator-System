"use client";

import Link from "next/link";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { Button, Input } from "@/components/ui";

function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (password !== confirm) {
      toast.error("Passwords do not match.");
      return;
    }
    setPending(true);
    try {
      await api("/api/v1/auth/reset-password", { method: "POST", body: JSON.stringify({ token, password }) });
      toast.success("Password updated. Sign in with your new password.");
      router.push("/login");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Unable to reset your password.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-6">
      <div className="w-full max-w-[400px] rounded border border-[var(--line)] bg-white p-7">
        <h1 className="text-lg font-semibold">Choose a new password</h1>
        <p className="mt-1 text-[13px] text-[var(--muted)]">Paste the reset token you received, then set a new password.</p>
        <form className="mt-6 space-y-4" onSubmit={onSubmit}>
          <label className="block text-[12px] font-medium text-[var(--muted)]">
            Reset token
            <Input className="mt-1" value={token} onChange={(e) => setToken(e.target.value)} required />
          </label>
          <label className="block text-[12px] font-medium text-[var(--muted)]">
            New password
            <Input className="mt-1" type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} required autoComplete="new-password" />
          </label>
          <label className="block text-[12px] font-medium text-[var(--muted)]">
            Confirm password
            <Input className="mt-1" type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} minLength={8} required autoComplete="new-password" />
          </label>
          <Button type="submit" className="w-full" disabled={pending}>
            {pending ? "Updating…" : "Update password"}
          </Button>
        </form>
        <p className="mt-4 text-[13px] text-[var(--muted)]">
          <Link href="/login" className="font-medium text-[var(--accent)]">
            Back to sign in
          </Link>
        </p>
      </div>
    </div>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={null}>
      <ResetPasswordForm />
    </Suspense>
  );
}
