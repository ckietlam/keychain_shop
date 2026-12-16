"use client";

import React, { useState } from "react";
import Link from "next/link";
import { FaWandMagicSparkles, FaArrowRight } from "react-icons/fa6";

const CustomizationHighlight = () => {
  const [previewText, setPreviewText] = useState("ANH TUẤN");
  const [selectedColor, setSelectedColor] = useState("Cam Pastel");
  const [selectedSize, setSelectedSize] = useState("6cm");

  const colors = [
    { name: "Cam Pastel", hex: "#E06D53" },
    { name: "Xanh Navy", hex: "#1E293B" },
    { name: "Trắng Kem", hex: "#F5F3EF" },
    { name: "Đen Nhám", hex: "#18181B" },
  ];

  const sizes = ["6cm", "8cm", "10cm"];
  const finish = colors.find((color) => color.name === selectedColor) ?? colors[0];
  const lettering = previewText.trim() || "TÊN CỦA BẠN";
  const previewWidth = selectedSize === "6cm" ? "60%" : selectedSize === "8cm" ? "74%" : "88%";

  return (
    <section className="py-16 sm:py-24 bg-gradient-to-b from-[#FAF9F6] to-[#FFFDF9] border-b border-[#E7E5E4] relative overflow-hidden">
      <div className="max-w-screen-2xl mx-auto px-4 sm:px-6 lg:px-12 relative z-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          {/* CỘT TRÁI: GIỚI THIỆU KHẢ NĂNG CÁ NHÂN HÓA */}
          <div className="lg:col-span-6 flex flex-col items-start">
            <span className="text-xs font-bold uppercase tracking-wider text-[#E06D53] bg-[#FDF2EE] px-3.5 py-1.5 rounded-full inline-flex items-center gap-1.5 mb-4 shadow-sm">
              <FaWandMagicSparkles />
              <span>Tính Năng Độc Đáo Nhất</span>
            </span>

            <h2 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-[#1E2229] tracking-tight leading-tight">
              Tạo móc khóa mang dấu ấn của riêng bạn
            </h2>

            <p className="mt-4 text-sm sm:text-base text-gray-600 leading-relaxed">
              Không còn những chiếc móc khóa đại trà. Tại Craft3D, mỗi sản phẩm đều được in 3D và khắc tên chính xác theo thông tin bạn mong muốn.
            </p>

            {/* Quy trình 4 bước */}
            <div className="mt-8 space-y-4 w-full">
              <div className="flex items-start gap-3.5">
                <span className="w-7 h-7 rounded-full bg-[#1E2229] text-white flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5">
                  1
                </span>
                <div>
                  <h4 className="text-sm font-bold text-[#1E2229]">Chọn mẫu phôi & kích thước</h4>
                  <p className="text-xs text-gray-500 mt-0.5">Đa dạng kích thước tiêu chuẩn 6cm, 8cm, 10cm phù hợp balo, chìa khóa xe.</p>
                </div>
              </div>

              <div className="flex items-start gap-3.5">
                <span className="w-7 h-7 rounded-full bg-[#E06D53] text-white flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5">
                  2
                </span>
                <div>
                  <h4 className="text-sm font-bold text-[#1E2229]">Nhập tên & thông điệp khắc</h4>
                  <p className="text-xs text-gray-500 mt-0.5">Hỗ trợ tiếng Việt có dấu, chọn kiểu chữ thư pháp, hiện đại hoặc viết tay.</p>
                </div>
              </div>

              <div className="flex items-start gap-3.5">
                <span className="w-7 h-7 rounded-full bg-[#1E2229] text-white flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5">
                  3
                </span>
                <div>
                  <h4 className="text-sm font-bold text-[#1E2229]">Tích hợp mã QR thông minh</h4>
                  <p className="text-xs text-gray-500 mt-0.5">Tùy chọn gắn mã QR dẫn đến trang cá nhân, số điện thoại khẩn cấp hoặc tin nhắn đặc biệt.</p>
                </div>
              </div>

              <div className="flex items-start gap-3.5">
                <span className="w-7 h-7 rounded-full bg-[#E06D53] text-white flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5">
                  4
                </span>
                <div>
                  <h4 className="text-sm font-bold text-[#1E2229]">Xem trước mẫu và đặt hàng</h4>
                  <p className="text-xs text-gray-500 mt-0.5">Thử tên, màu và kích thước minh họa trước khi chọn sản phẩm.</p>
                </div>
              </div>
            </div>

            <div className="mt-10">
              <Link
                href="/product/moc-khoa-ten-cua-ban"
                className="inline-flex items-center gap-2 px-7 py-3.5 rounded-xl bg-[#E06D53] text-white font-semibold text-sm hover:bg-[#C85A42] shadow-sm transition-all"
              >
                <span>Tùy biến Móc khóa 3D thẻ bài ngay</span>
                <FaArrowRight className="text-xs" />
              </Link>
            </div>
          </div>

          {/* CỘT PHẢI: TRẢI NGHIỆM THỬ TÙY BIẾN TƯƠNG TÁC */}
          <div className="lg:col-span-6 flex justify-center">
            <div className="w-full max-w-lg bg-white rounded-3xl p-6 sm:p-8 border border-[#E7E5E4] shadow-xl">
              <div className="flex items-center justify-between pb-4 border-b border-gray-100">
                <div className="flex items-center gap-2">
                  <FaWandMagicSparkles className="text-[#E06D53]" />
                  <span className="text-sm font-bold text-[#1E2229]">Thử Nghiệm Cá Nhân Hóa</span>
                </div>
                <span className="text-[11px] text-gray-400">Xem trước trực tiếp</span>
              </div>

              <figure className="my-6 rounded-2xl bg-[#F3EEE6] px-4 py-5 sm:px-6">
                <div className="flex items-center justify-between text-xs text-[#595149]">
                  <span className="font-mono">{selectedSize.replace("cm", " cm")}</span>
                  <span>{selectedColor}</span>
                </div>
                <div className="flex min-h-40 items-center justify-center py-5 sm:min-h-48">
                  <div
                    data-testid="keychain-preview"
                    className="relative flex aspect-[3/1] items-center justify-center rounded-[18px] border border-black/20 pl-[15%] pr-[7%] text-center transition-[width,background-color] motion-reduce:transition-none"
                    style={{
                      width: previewWidth,
                      backgroundColor: finish.hex,
                      backgroundImage: "linear-gradient(155deg, #ffffff24, transparent 60%), repeating-linear-gradient(0deg, #00000008 0px, transparent 1px, transparent 3px)",
                      color: selectedColor === "Trắng Kem" ? "#34302B" : "#FFF9F0",
                      boxShadow: "inset 0 2px 2px #ffffff42, inset 0 -3px 4px #00000028, 0 5px 0 #00000030, 0 12px 20px #40321d38",
                    }}
                  >
                    <span aria-hidden="true" className="absolute -left-5 top-1/2 z-10 h-11 w-11 -translate-y-1/2 rounded-full border-[5px] border-[#8D9499] border-t-[#F7FAFC] border-b-[#53595F] shadow-sm" />
                    <span aria-hidden="true" className="absolute left-[7%] top-1/2 h-3 w-3 -translate-y-1/2 rounded-full bg-[#E4DACC] shadow-inner" />
                    <span
                      className="min-w-0 break-words font-extrabold leading-tight"
                      style={{
                        fontSize: lettering.length > 12
                          ? "clamp(0.68rem, 2vw, 1rem)"
                          : "clamp(0.84rem, 2.6vw, 1.3rem)",
                        textShadow: "0 1px 1px #00000045",
                      }}
                    >
                      {lettering}
                    </span>
                  </div>
                </div>
                <figcaption className="text-center text-[11px] text-[#595149]">
                  Minh họa mặt thẻ. Kích thước trên màn hình thay đổi theo lựa chọn.
                </figcaption>
              </figure>

              {/* Điều khiển tương tác */}
              <div className="space-y-4">
                <div>
                  <label htmlFor="engraving-preview-name" className="block text-xs font-semibold text-gray-700 mb-1.5">
                    1. Nhập tên bạn muốn khắc thử:
                  </label>
                  <input
                    id="engraving-preview-name"
                    type="text"
                    maxLength={20}
                    value={previewText}
                    onChange={(e) => setPreviewText(e.target.value.toUpperCase())}
                    placeholder="VD: MINH KHANG"
                    className="w-full rounded-xl border border-gray-200 bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#1E2229] font-medium outline-none focus:border-[#E06D53] focus:bg-white focus:ring-2 focus:ring-[#E06D53]/20 transition-all uppercase"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1.5">
                    2. Chọn kích thước móc khóa:
                  </label>
                  <div className="grid grid-cols-3 gap-2">
                    {sizes.map((s) => (
                      <button
                        key={s}
                        type="button"
                        aria-pressed={selectedSize === s}
                        onClick={() => setSelectedSize(s)}
                        className={`py-2 text-xs font-semibold rounded-lg border transition-all ${
                          selectedSize === s
                            ? "bg-[#1E2229] text-white border-[#1E2229] shadow-sm"
                            : "bg-[#FAF9F6] text-gray-700 border-gray-200 hover:bg-white"
                        }`}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1.5">
                    3. Chọn tông màu hoàn thiện:
                  </label>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    {colors.map((c) => (
                      <button
                        key={c.name}
                        type="button"
                        aria-pressed={selectedColor === c.name}
                        onClick={() => setSelectedColor(c.name)}
                        className={`flex-1 py-1.5 px-2 text-[11px] font-medium rounded-lg border flex items-center justify-center gap-1.5 transition-all ${
                          selectedColor === c.name
                            ? "border-[#E06D53] bg-[#FDF2EE] text-[#E06D53] font-bold"
                            : "border-gray-200 bg-[#FAF9F6] text-gray-600 hover:bg-white"
                        }`}
                      >
                        <span
                          className="w-2.5 h-2.5 rounded-full border border-gray-300"
                          style={{ backgroundColor: c.hex }}
                        />
                        <span>{c.name}</span>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default CustomizationHighlight;
