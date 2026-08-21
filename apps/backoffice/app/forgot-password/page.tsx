"use client";

import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import { Button, Input } from "@/components/ui";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [pending, setPending] = useState(false);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [sent, setSent] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setPending(true);
    try {
      const result = await api<{ message: string; details: { dev_token?: string } }>("/api/v1/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setSent(true);
      setDevToken(result.details?.dev_token ?? null);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Unable to request a password reset.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-6">
      <div className="w-full max-w-[400px] rounded border border-[var(--line)] bg-white p-7">
        <h1 className="text-lg font-semibold">Reset your password</h1>
        <p className="mt-1 text-[13px] text-[var(--muted)]">Enter your staff account email and we&apos;ll issue a reset link.</p>
        {!sent ? (
          <form className="mt-6 space-y-4" onSubmit={onSubmit}>
            <label className="block text-[12px] font-medium text-[var(--muted)]">
              Email
              <Input className="mt-1" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="username" />
            </label>
            <Button type="submit" className="w-full" disabled={pending}>
              {pending ? "Sending…" : "Send reset link"}
            </Button>
          </form>
        ) : (
          <div className="mt-6 space-y-4">
            <p className="text-[13px]">If an account exists for that email, a reset link was issued. Check your inbox for further instructions.</p>
            {devToken && (
              <div className="rounded border border-dashed border-[var(--line)] p-3 text-[12px]">
                <p className="font-medium">Development environment</p>
                <p className="mt-1 text-[var(--muted)]">No email service is configured locally, so here is the reset token directly:</p>
                <p className="mt-2 break-all font-mono">{devToken}</p>
                <Link href={`/reset-password?token=${encodeURIComponent(devToken)}`} className="mt-2 inline-block font-medium text-[var(--accent)]">
                  Continue to reset password →
                </Link>
              </div>
            )}
          </div>
        )}
        <p className="mt-4 text-[13px] text-[var(--muted)]">
          <Link href="/login" className="font-medium text-[var(--accent)]">
            Back to sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
