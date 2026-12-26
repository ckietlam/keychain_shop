"use client";

import toast from "react-hot-toast";

const MAX_BYTES = 5 * 1024 * 1024;

export default function AdminProductImageInput({
  disabled,
  onSelect,
  className,
}: {
  disabled: boolean;
  onSelect: (file: File | null) => void;
  className: string;
}) {
  return (
    <label className={`block w-full text-xs text-gray-600 ${className}`}>
      <input
        type="file"
        accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
        disabled={disabled}
        className="file-input file-input-bordered file-input-sm mb-1.5 w-full bg-white"
        onChange={(event) => {
          const file = event.currentTarget.files?.[0];
          if (file && file.size > MAX_BYTES) {
            event.currentTarget.value = "";
            onSelect(null);
            toast.error("Ảnh vượt quá 5 MB. Vui lòng chọn ảnh nhỏ hơn.");
            return;
          }
          onSelect(file ?? null);
        }}
      />
      PNG, JPG, JPEG hoặc WebP · Tối đa 5 MB mỗi ảnh
    </label>
  );
}
