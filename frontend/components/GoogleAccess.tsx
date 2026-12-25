"use client";
import { getProviders, signIn } from "next-auth/react";
import { useEffect, useState } from "react";
import { FcGoogle } from "react-icons/fc";

export default function GoogleAccess({ callbackUrl, register = false }: { callbackUrl: string; register?: boolean }) {
  const [enabled, setEnabled] = useState(false);
  useEffect(() => {
    getProviders().then(providers => setEnabled(Boolean(providers?.google))).catch(() => setEnabled(false));
  }, []);
  if (!enabled) return null;
  // NextAuth preserves this destination through Google's verified callback.
  const destination = register
    ? `/register?google=signup&returnUrl=${encodeURIComponent(callbackUrl)}`
    : callbackUrl;
  return (
    <div className="mt-6 border-t border-gray-100 pt-5">
      <button type="button" onClick={() => signIn("google", { callbackUrl: destination })}
        className="flex w-full items-center justify-center gap-2 rounded-xl border border-gray-200 bg-white px-4 py-3 text-xs font-semibold text-gray-700 transition-colors hover:bg-gray-50">
        <FcGoogle className="text-lg" />
        {register ? "Đăng ký bằng Google" : "Đăng nhập bằng Google"}
      </button>
    </div>
  );
}
