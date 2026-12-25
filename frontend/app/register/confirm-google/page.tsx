import Link from "next/link";
import { redirect } from "next/navigation";
import { FcGoogle } from "react-icons/fc";
import { readGoogleConfirmation } from "@/utils/googleConfirmation";
import GoogleDecision from "./GoogleDecision";

export default async function ConfirmGooglePage({
  searchParams,
}: { searchParams: Promise<{ request?: string }> }) {
  const { request } = await searchParams;
  const proof = await readGoogleConfirmation(request);

  async function decline() {
    "use server";
    const current = await readGoogleConfirmation(request, true);
    redirect(current ? `/register?returnUrl=${encodeURIComponent(current.returnUrl)}` : "/register");
  }

  return (
    <div className="flex min-h-[65vh] items-center justify-center bg-[#FAF9F6] px-4 py-12">
      <section className="w-full max-w-md rounded-3xl border border-[#E7E5E4] bg-white p-7 text-center shadow-sm sm:p-9">
        <FcGoogle className="mx-auto mb-5 text-4xl" aria-hidden />
        {proof && request ? (
          <>
            <h1 className="text-2xl font-extrabold text-[#1E2229]">Tài khoản đã tồn tại</h1>
            <p className="mt-3 text-sm leading-6 text-gray-600">
              Email <strong className="break-all text-[#1E2229]">{proof.email}</strong> đã đăng ký tại Craft3D.
              Bạn có muốn đăng nhập ngay bằng Google không?
            </p>
            <GoogleDecision request={request} returnUrl={proof.returnUrl} decline={decline} />
          </>
        ) : (
          <>
            <h1 className="text-xl font-bold">Yêu cầu xác nhận đã hết hạn</h1>
            <Link className="mt-5 inline-block font-semibold text-[#B6482D]" href="/register">
              Quay lại đăng ký
            </Link>
          </>
        )}
      </section>
    </div>
  );
}
