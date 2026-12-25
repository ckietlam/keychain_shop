"use client";

import { sessionUserId } from "@/lib/sessionUser";
import { useSession } from "next-auth/react";
import { useState } from "react";
import { FaBan, FaTruck } from "react-icons/fa6";
import toast from "react-hot-toast";
import { orderService } from "@/services/apiService";
import { CustomerOrder } from "@/types/order";

export default function CustomerOrderActions({ order, onChange }: {
  order: CustomerOrder;
  onChange: (updated: CustomerOrder) => void;
}) {
  const { data } = useSession();
  const [action, setAction] = useState<"cod" | "cancel" | null>(null);
  const [busy, setBusy] = useState(false);
  if (!sessionUserId(data) || sessionUserId(data) !== order.userId || order.paymentStatus !== "PENDING" ||
      !["PENDING", "PENDING_PAYMENT"].includes(order.status)) return null;
  const sepay = ["SEPAY", "SEPAY_QR"].includes(order.paymentMethod);

  async function confirm() {
    if (!action || busy) return;
    setBusy(true);
    try {
      const updated = await orderService.change(order.orderCode, action);
      onChange(updated);
      setAction(null);
      toast.success(action === "cod" ? "Đã chuyển sang thanh toán khi nhận hàng" : "Đã hủy đơn hàng");
    } catch (error: any) {
      toast.error(typeof error.details === "string" ? error.details : "Không thể cập nhật đơn. Vui lòng tải lại trang.");
    } finally {
      setBusy(false);
    }
  }

  const button = "inline-flex items-center justify-center gap-2 rounded-xl border px-4 py-2.5 text-xs font-semibold transition-colors disabled:opacity-50";
  return (
    <div className="mt-4 flex flex-wrap justify-center gap-2 border-t border-gray-100 pt-4">
      {action ? (
        <div className="w-full rounded-2xl bg-[#FAF9F6] p-4 text-center text-sm text-[#1E2229]">
          <strong>{action === "cod" ? "Chuyển sang COD" : "Hủy đơn hàng"} #{order.orderCode}?</strong>
          <p className="mx-auto mt-1 max-w-md text-xs leading-5 text-gray-600">
            {action === "cod" ? "Giữ nguyên sản phẩm và tổng tiền. Bạn sẽ trả tiền khi nhận hàng."
              : "Cửa hàng sẽ ngừng xử lý đơn. Bạn cần đặt lại nếu đổi ý."}
            {sepay && " Nếu đã chuyển tiền, hãy kiểm tra thanh toán trước."}
          </p>
          <div className="mt-3 flex flex-wrap justify-center gap-2">
            <button type="button" disabled={busy} className={button + " border-gray-200 bg-white hover:bg-gray-50"} onClick={() => setAction(null)}>Quay lại</button>
            <button type="button" disabled={busy} onClick={confirm}
              className={button + (action === "cod" ? " border-[#1E2229] bg-[#1E2229] text-white" : " border-rose-700 bg-rose-700 text-white")}>
              {busy ? "Đang cập nhật…" : action === "cod" ? "Xác nhận đổi COD" : "Xác nhận hủy đơn"}
            </button>
          </div>
        </div>
      ) : (
        <>
          {sepay && <button type="button" className={button + " border-[#E7E5E4] text-[#1E2229] hover:bg-[#FAF9F6]"} onClick={() => setAction("cod")}><FaTruck />Chuyển sang COD</button>}
          <button type="button" className={button + " border-rose-200 text-rose-700 hover:bg-rose-50"} onClick={() => setAction("cancel")}><FaBan />Hủy đơn hàng</button>
        </>
      )}
    </div>
  );
}
