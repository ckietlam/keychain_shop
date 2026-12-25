import { FaRegEnvelope } from "react-icons/fa6";

export default function OrderEmailHint() {
  return (
    <aside className="flex items-start gap-3 rounded-2xl border border-[#E7E5E4] bg-[#FAF9F6] p-4 text-left text-xs leading-5 text-gray-600 sm:text-sm">
      <FaRegEnvelope aria-hidden className="mt-0.5 shrink-0 text-lg text-[#B6482D]" />
      <div>
        <p className="mb-1 font-bold text-[#1E2229]">Chưa thấy email cập nhật đơn hàng?</p>
        Tìm mã đơn trong hộp thư của địa chỉ đã dùng khi đặt hàng và kiểm tra mục <strong>Thư rác</strong>.
        Nếu đúng là thư từ Craft3D, hãy chọn <strong>Không phải thư rác</strong>.
      </div>
    </aside>
  );
}
