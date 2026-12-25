"use client";
import OrderEmailHint from "@/components/OrderEmailHint";

import React, { useEffect, useState, useCallback } from "react";
import { useParams, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useSession } from "next-auth/react";
import { sessionUserId } from "@/lib/sessionUser";
import Image from "next/image";
import { orderService, paymentService } from "@/services/apiService";
import { CustomerOrder } from "@/types/order";
import {
  FaCircleCheck,
  FaTruck,
  FaClock,
  FaWandMagicSparkles,
  FaArrowRight,
  FaMagnifyingGlass,
  FaQrcode,
  FaRotate,
  FaTriangleExclamation,
  FaSpinner,
} from "react-icons/fa6";
import { sanitize } from "@/lib/sanitize";
import CustomerOrderActions from "@/components/CustomerOrderActions";
import { formatVND } from "@/types/cart";
import toast from "react-hot-toast";

// Helper để submit form SePay Gateway ẩn
function submitSepayForm(actionUrl: string, fields: Record<string, string | number>) {
  if (typeof window === "undefined") return;
  const formEl = document.createElement("form");
  formEl.method = "POST";
  formEl.action = actionUrl;
  formEl.style.display = "none";

  for (const [key, value] of Object.entries(fields)) {
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = key;
    input.value = String(value);
    formEl.appendChild(input);
  }

  document.body.appendChild(formEl);
  formEl.submit();
}

export default function OrderConfirmationPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const { data: session } = useSession();
  const lookupScope = "lookup:" + (sessionUserId(session) || "guest") + ":";

  const orderCode = params?.orderCode as string;
  const [order, setOrder] = useState<CustomerOrder | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isRetryingPayment, setIsRetryingPayment] = useState(false);
  const [isCheckingStatus, setIsCheckingStatus] = useState(false);

  const paymentStatusParam = searchParams.get("payment_status");

  const fetchOrder = useCallback(async () => {
    if (!orderCode) return;
    const contact = sessionStorage.getItem(lookupScope + orderCode);
    try {
      setLoading(true);
      setError(null);
      const data = contact ? await orderService.lookup(orderCode, contact) : await orderService.mine(orderCode);
      setOrder(data);
    } catch (err: any) {
      setError("Đăng nhập bằng tài khoản đã đặt hàng hoặc tra cứu bằng mã đơn và thông tin liên hệ.");
    } finally {
      setLoading(false);
    }
  }, [orderCode, lookupScope]);

  useEffect(() => {
    fetchOrder();
  }, [fetchOrder]);

  const pendingQR = !!order && ["SEPAY", "SEPAY_QR"].includes(order.paymentMethod)
    && order.paymentStatus === "PENDING" && order.status !== "CANCELLED";
  const [gatewayReady, setGatewayReady] = useState<boolean | null>(null);
  useEffect(() => {
    if (pendingQR) paymentService.availability().then(info => setGatewayReady(info.available))
      .catch(() => setGatewayReady(false));
  }, [pendingQR]);

  const checkPayment = useCallback(async (manual: boolean) => {
    if (!order || !pendingQR) return;
    if (manual) setIsCheckingStatus(true);
    try {
      const result = await paymentService.getSepayStatus(order.orderCode, order.email);
      if (result.paymentStatus !== order.paymentStatus || result.status !== order.status ||
          result.paymentMethod !== order.paymentMethod) {
        await fetchOrder();
        if (result.paymentStatus === "PAID") toast.success("Đã nhận thanh toán SePay.");
      } else if (manual) {
        toast("Chưa nhận được xác nhận từ SePay. Nếu đã chuyển tiền, vui lòng chờ và không chuyển lại.");
      }
    } catch (err: any) {
      if (manual) toast.error("Chưa thể kiểm tra thanh toán. Vui lòng thử lại sau.");
      if ([401, 403, 404].includes(err.statusCode)) setGatewayReady(false);
    } finally {
      if (manual) setIsCheckingStatus(false);
    }
  }, [order, pendingQR, fetchOrder]);

  useEffect(() => {
    if (!pendingQR || !gatewayReady) return;
    const timer = setInterval(() => void checkPayment(false), 6000);
    return () => clearInterval(timer);
  }, [pendingQR, gatewayReady, checkPayment]);

  const handlePayNow = async () => {
    if (!order || !pendingQR || isRetryingPayment) return;
    setIsRetryingPayment(true);
    const notice = toast.loading("Đang mở cổng SePay…");
    try {
      const session = await paymentService.createSepayCheckoutSession(order.orderCode, order.email, order.phone);
      if (session.checkoutUrl && session.fields) {
        submitSepayForm(session.checkoutUrl, session.fields);
      } else {
        await fetchOrder();
      }
    } catch (err: any) {
      if (err.statusCode === 503) setGatewayReady(false);
      toast.error(typeof err.details === "string" ? err.details : "Chưa thể mở cổng SePay. Vui lòng thử lại.");
    } finally {
      toast.dismiss(notice);
      setIsRetryingPayment(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center bg-[#FAF9F6] py-16">
        <div className="w-12 h-12 border-4 border-[#E06D53] border-t-transparent rounded-full animate-spin mb-4" />
        <p className="text-gray-600 text-sm font-medium">Đang tải thông tin xác nhận đơn hàng...</p>
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center bg-[#FAF9F6] py-16 px-4 text-center">
        <div className="w-16 h-16 bg-rose-100 text-rose-600 rounded-2xl flex items-center justify-center text-2xl mb-4 font-bold">
          !
        </div>
        <h2 className="text-xl sm:text-2xl font-bold text-[#1E2229] mb-2">Không tìm thấy thông tin đơn hàng</h2>
        <p className="text-gray-500 text-xs sm:text-sm max-w-md mb-6">{error || "Vui lòng kiểm tra lại mã đơn hàng hoặc thông tin xác thực."}</p>
        <Link
          href={`/order-lookup?code=${encodeURIComponent(orderCode)}`}
          className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#1E2229] text-white font-semibold text-xs sm:text-sm hover:bg-[#2D323C] transition-all"
        >
          <FaMagnifyingGlass /> Đến trang tra cứu đơn hàng
        </Link>
      </div>
    );
  }

  const items = order.products || [];
  const isCOD = order.paymentMethod === "COD";
  const isSepay = order.paymentMethod === "SEPAY" || order.paymentMethod === "SEPAY_QR";
  const isPaid = order.paymentStatus === "PAID";
  const cancelledOrder = order.status === "CANCELLED";
  const refund = order.paymentStatus === "REFUND_PENDING";
  const isCancelled = paymentStatusParam === "cancelled" && pendingQR;

  // Lấy mã giao dịch SePay nếu có
  const sepayPayment = (order.payments || []).find((p) => p.provider === "SEPAY" && p.status === "SUCCESS");
  const txnRef = sepayPayment?.txnRef;

  return (
    <div className="min-h-screen bg-[#FAF9F6] py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-3xl mx-auto flex flex-col gap-y-6">
        {/* THÔNG BÁO HỦY THANH TOÁN (NẾU USER BẤM HỦY TỪ SEPAY GATEWAY) */}
        {isCancelled && !isPaid && (
          <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 text-xs sm:text-sm flex items-start gap-3">
            <FaTriangleExclamation className="text-amber-600 text-lg flex-shrink-0 mt-0.5" />
            <div>
              <strong className="block text-amber-950 font-bold mb-0.5">Giao dịch thanh toán chưa hoàn tất</strong>
              Bạn đã quay lại từ cổng thanh toán SePay. Đơn hàng vẫn được lưu ở trạng thái chờ thanh toán. Nếu đã chuyển tiền, vui lòng kiểm tra trạng thái trước khi thử lại.
            </div>
          </div>
        )}

        {/* BANNER TRẠNG THÁI */}
        <div className="bg-white rounded-3xl p-6 sm:p-10 border border-[#E7E5E4] shadow-sm text-center">
          {cancelledOrder || refund ? (
            <FaTriangleExclamation className="mx-auto mb-4 text-3xl text-amber-600" />
          ) : isPaid ? (
            <div className="w-16 h-16 bg-emerald-100 text-emerald-600 rounded-2xl flex items-center justify-center text-3xl mx-auto mb-4">
              <FaCircleCheck />
            </div>
          ) : isSepay ? (
            <div className="w-16 h-16 bg-blue-100 text-blue-600 rounded-2xl flex items-center justify-center text-3xl mx-auto mb-4">
              <FaQrcode />
            </div>
          ) : (
            <div className="w-16 h-16 bg-emerald-100 text-emerald-600 rounded-2xl flex items-center justify-center text-3xl mx-auto mb-4">
              <FaCircleCheck />
            </div>
          )}

          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#1E2229] mb-2 tracking-tight">
            {refund ? "Đang đối soát hoàn tiền" : cancelledOrder ? "Đơn hàng đã hủy" : isPaid
              ? "Thanh toán thành công!"
              : isSepay
              ? "Đơn hàng đang chờ thanh toán VietQR"
              : "Đặt hàng thành công!"}
          </h1>

          <p className="text-gray-600 text-xs sm:text-sm max-w-lg mx-auto leading-relaxed">
            {refund ? "Cửa hàng sẽ liên hệ để xử lý khoản tiền đã nhận. Vui lòng không chuyển thêm." : cancelledOrder ? "Bạn không cần thanh toán cho đơn này." : isPaid ? (
              <>
                Cảm ơn bạn, <strong>{order.fullName || `${order.lastname} ${order.name}`.trim()}</strong>! Craft3D đã ghi nhận thanh toán cho đơn hàng của bạn.
              </>
            ) : isSepay ? (
              <>
                Cảm ơn bạn, <strong>{order.fullName || `${order.lastname} ${order.name}`.trim()}</strong>! Đơn hàng của bạn đã được khởi tạo. Hãy kiểm tra trạng thái nếu bạn đã chuyển tiền.
              </>
            ) : (
              <>
                Cảm ơn bạn, <strong>{order.fullName || `${order.lastname} ${order.name}`.trim()}</strong>! Đơn hàng COD của bạn đã được xưởng tiếp nhận và sẽ sớm được gia công chế tác.
              </>
            )}
          </p>

          <div className="mx-auto mt-5 max-w-md"><OrderEmailHint /></div>

          {/* HỘP TÓM TẮT MÃ ĐƠN & PHƯƠNG THỨC */}
          <div className="mt-6 p-5 rounded-2xl bg-[#FDF2EE] border border-[#E06D53]/20 inline-block text-left max-w-md w-full">
            <div className="flex justify-between items-center text-sm border-b border-[#E06D53]/20 pb-2.5 mb-2.5">
              <span className="text-gray-600 text-xs">Mã đơn hàng:</span>
              <strong className="text-base text-[#E06D53] font-mono tracking-wider font-extrabold">{order.orderCode}</strong>
            </div>

            <div className="flex justify-between items-center text-xs text-gray-600">
              <span>Phương thức thanh toán:</span>
              <span className="font-semibold text-gray-800">
                {isCOD ? "COD (Thanh toán khi nhận hàng)" : "Chuyển khoản VietQR (Cổng SePay)"}
              </span>
            </div>

            <div className="flex justify-between items-center text-xs text-gray-600 mt-2">
              <span>Trạng thái thanh toán:</span>
              {refund ? "Chờ hoàn tiền" : cancelledOrder ? "Đã hủy" : isPaid ? (
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800 flex items-center gap-1">
                  <FaCircleCheck className="text-[10px]" /> ĐÃ THANH TOÁN
                </span>
              ) : (
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-800 flex items-center gap-1">
                  <FaClock className="text-[10px]" /> CHỜ THANH TOÁN
                </span>
              )}
            </div>

            {txnRef && (
              <div className="flex justify-between items-center text-xs text-gray-600 mt-2 pt-2 border-t border-[#E06D53]/20">
                <span>Mã giao dịch (TxnRef):</span>
                <span className="font-mono font-bold text-gray-800">{txnRef}</span>
              </div>
            )}

            <div className="flex justify-between items-center text-xs text-gray-600 mt-2">
              <span>Trạng thái tiến độ:</span>
              <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-gray-100 text-gray-800">
                {cancelledOrder ? "Đã hủy" : order.status === "PENDING" ? "Chờ xác nhận" : order.status === "PENDING_PAYMENT" ? "Chờ thanh toán" : order.status}
              </span>
            </div>
          </div>

          {/* NÚT HÀNH ĐỘNG THANH TOÁN SEPAY KHI PENDING */}
          {pendingQR && gatewayReady === false && (
            <p className="mt-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-900">VietQR tạm ngừng. Nếu chưa chuyển tiền, bạn có thể đổi sang COD khi đơn còn chờ duyệt.</p>
          )}
          {pendingQR && (
            <div className="mt-6 flex flex-col sm:flex-row gap-3 justify-center items-center max-w-md mx-auto">
              <button
                onClick={handlePayNow}
                disabled={isRetryingPayment || !gatewayReady}
                className="w-full sm:flex-1 py-3 px-4 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs sm:text-sm shadow-sm transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
              >
                {isRetryingPayment ? (
                  <>
                    <FaSpinner className="animate-spin text-sm" /> Đang chuyển hướng...
                  </>
                ) : (
                  <>
                    <FaQrcode className="text-sm" /> Thanh toán ngay bằng VietQR
                  </>
                )}
              </button>

              <button
                onClick={() => void checkPayment(true)}
                disabled={isCheckingStatus}
                className="w-full sm:flex-1 py-3 px-4 rounded-xl border border-gray-300 text-gray-700 hover:bg-gray-50 font-bold text-xs sm:text-sm transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
              >
                {isCheckingStatus ? (
                  <>
                    <FaSpinner className="animate-spin text-sm" /> Đang kiểm tra...
                  </>
                ) : (
                  <>
                    <FaRotate className="text-sm" /> Kiểm tra thanh toán
                  </>
                )}
              </button>
            </div>
          )}
          <CustomerOrderActions order={order} onChange={setOrder} />
        </div>

        {/* CHI TIẾT SẢN PHẨM & CÁ NHÂN HÓA */}
        <div className="bg-white rounded-3xl p-6 sm:p-8 border border-[#E7E5E4] shadow-sm">
          <h2 className="text-base sm:text-lg font-bold text-[#1E2229] border-b border-gray-100 pb-3 mb-4">
            Sản phẩm đã đặt ({items.length} món)
          </h2>

          <div className="divide-y divide-gray-100">
            {items.map((item) => (
              <div key={item.id} className="py-4 flex gap-4 text-xs sm:text-sm">
                <div className="w-16 h-16 rounded-xl border border-gray-100 bg-[#FAF9F6] flex-shrink-0 p-1 flex items-center justify-center">
                  <Image
                    src={
                      item.product?.mainImage
                        ? item.product.mainImage.startsWith("/")
                          ? item.product.mainImage
                          : `/${item.product.mainImage}`
                        : "/images/products/keychain-the-bai-front-back.jpg"
                    }
                    alt={item.productTitle}
                    width={64}
                    height={64}
                    className="object-contain w-full h-full"
                  />
                </div>

                <div className="flex-1 min-w-0">
                  <h3 className="font-bold text-[#1E2229] text-sm sm:text-base">{sanitize(item.productTitle)}</h3>
                  {item.sizeLabel && (
                    <p className="text-gray-500 mt-0.5 text-xs">
                      Kích thước: <strong>{item.sizeLabel}</strong> | Số lượng: <strong>{item.quantity}</strong>
                    </p>
                  )}

                  {/* Chi tiết khắc tên */}
                  {item.customText && (
                    <div className="mt-2 p-2 rounded-lg bg-[#FAF9F6] border border-gray-200 text-xs">
                      <span className="font-semibold text-gray-800 flex items-center gap-1">
                        <FaWandMagicSparkles className="text-[#E06D53]" />
                        Chữ khắc: <strong className="text-[#1E2229] uppercase">&quot;{item.customText}&quot;</strong>
                      </span>
                      {item.customFont && <span className="text-gray-400 block mt-0.5 text-[11px]">Font: {item.customFont}</span>}
                    </div>
                  )}
                </div>

                <div className="text-right flex-shrink-0">
                  <span className="font-extrabold text-[#1E2229] text-sm sm:text-base">
                    {formatVND(item.unitPrice * item.quantity)}
                  </span>
                  <span className="block text-[11px] text-gray-400 mt-0.5">
                    {formatVND(item.unitPrice)} / món
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Chi tiết tài chính */}
          <div className="pt-4 border-t border-gray-100 mt-4 space-y-2 text-xs sm:text-sm text-gray-600">
            <div className="flex justify-between">
              <span>Tạm tính tiền hàng:</span>
              <span className="font-semibold text-[#1E2229]">{formatVND(order.subtotal)}</span>
            </div>
            <div className="flex justify-between">
              <span>Phí vận chuyển:</span>
              <span className="font-semibold text-[#1E2229]">
                {order.shippingFee === 0 ? (
                  <span className="text-emerald-600 font-bold">Miễn phí</span>
                ) : (
                  formatVND(order.shippingFee)
                )}
              </span>
            </div>
            <div className="pt-3 border-t border-gray-200 flex justify-between items-baseline text-sm sm:text-base font-bold text-[#1E2229]">
              <span>{cancelledOrder || refund ? "Tổng giá trị đơn:" : isPaid ? "Số tiền đã thanh toán:" : isSepay ? "Số tiền cần thanh toán VietQR:" : "Tổng thanh toán khi nhận hàng:"}</span>
              <span className="text-xl sm:text-2xl font-extrabold text-[#E06D53]">
                {formatVND(order.total)}
              </span>
            </div>
          </div>
        </div>

        {/* THÔNG TIN NHẬN HÀNG */}
        <div className="bg-white rounded-3xl p-6 sm:p-8 border border-[#E7E5E4] shadow-sm text-xs sm:text-sm">
          <h2 className="text-base sm:text-lg font-bold text-[#1E2229] border-b border-gray-100 pb-3 mb-3 flex items-center gap-2">
            <FaTruck className="text-[#E06D53]" /> Địa chỉ giao hàng
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-gray-700">
            <div>
              <p className="text-gray-400 text-xs mb-0.5">Người nhận:</p>
              <p className="font-bold text-[#1E2229]">{order.fullName || `${order.lastname} ${order.name}`}</p>
              <p className="mt-1">SĐT: <strong>{order.phone}</strong></p>
              <p>Email: {order.email}</p>
            </div>
            <div>
              <p className="text-gray-400 text-xs mb-0.5">Địa chỉ phát hàng:</p>
              <p className="font-medium text-[#1E2229] leading-relaxed">
                {[order.addressDetail, order.ward, order.district, order.province].filter(Boolean).join(", ") || order.adress}
              </p>
              {order.orderNotice && (
                <p className="mt-2 text-xs text-gray-500 italic bg-[#FAF9F6] p-2 rounded-lg border border-gray-100">
                  Ghi chú: &quot;{order.orderNotice}&quot;
                </p>
              )}
            </div>
          </div>
        </div>

        {/* HÀNH ĐỘNG TIẾP THEO */}
        <div className="flex flex-col sm:flex-row gap-3 justify-center pt-2">
          <Link
            href="/"
            className="flex-1 py-3.5 px-4 rounded-xl font-bold text-xs sm:text-sm bg-[#1E2229] text-white hover:bg-[#2D323C] shadow-sm text-center transition-all"
          >
            Tiếp tục mua sắm
          </Link>
          <Link
            href={`/order-lookup?code=${encodeURIComponent(orderCode)}`}
            className="flex-1 py-3.5 px-4 rounded-xl font-bold text-xs sm:text-sm border border-gray-300 text-gray-700 hover:bg-gray-50 text-center transition-all flex items-center justify-center gap-2"
          >
            <FaMagnifyingGlass className="text-xs" /> Tra cứu tiến độ đơn hàng
          </Link>
        </div>
      </div>
    </div>
  );
}
