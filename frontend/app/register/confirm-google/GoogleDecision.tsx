"use client";

import { signIn } from "next-auth/react";
import { useState } from "react";
import Link from "next/link";

export default function GoogleDecision({ request, returnUrl, decline }: {
  request: string;
  returnUrl: string;
  decline: () => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function accept() {
    setBusy(true);
    try {
      const result = await signIn("google-confirm", { request, callbackUrl: returnUrl, redirect: false });
      if (result?.ok && !result.error) {
        window.location.replace(returnUrl);
        return;
      }
    } catch {
      // A network interruption can leave the short-lived proof unusable.
    }
    setFailed(true);
  }

  if (failed) return (
    <p role="alert" className="mt-5 text-sm text-rose-700">
      Không thể xác nhận đăng nhập. <Link href="/register" className="underline">Vui lòng thử lại</Link>
    </p>
  );

  return (
    <form action={decline} onSubmit={() => setBusy(true)} className="mt-7 flex flex-col gap-3 text-sm font-bold">
      <button type="button" disabled={busy} onClick={accept}
        className="rounded-xl bg-[#1E2229] px-4 py-3 text-white hover:bg-[#B6482D] disabled:opacity-60">
        Có, đăng nhập ngay
      </button>
      <button type="submit" disabled={busy}
        className="rounded-xl border border-gray-200 px-4 py-3 text-gray-700 hover:bg-gray-50 disabled:opacity-60">
        Không, quay lại đăng ký
      </button>
    </form>
  );
}
