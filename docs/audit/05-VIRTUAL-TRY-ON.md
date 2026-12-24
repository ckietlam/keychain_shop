# 05 · Virtual Try On

**VERIFIED PASS** với ảnh nền và camera giả trên Edge. Camera vật lý **IMPLEMENTED BUT UNVERIFIED**. Ưu tiên demo bằng ảnh vì đã kiểm cả PNG tải xuống và giỏ hàng.

## Sản phẩm đã kiểm

- [Móc khóa tên của bạn](http://localhost:3000/product/moc-khoa-ten-cua-ban) · slug `moc-khoa-ten-cua-ban` · ID trong DB audit `f845ba08-1159-4d19-842e-fbf78b0aa189`. ID sinh mới, không dùng ID này làm hằng số. Đọc lại bằng `(Invoke-RestMethod http://localhost:3001/api/slugs/moc-khoa-ten-cua-ban).id`.
- `backend/apps/core/management/commands/seed_demo.py:8–68` dùng `get_or_create`, sửa ảnh fixture, không đặt lại stock đã dùng. MySQL sau hai lần seed có 1 sản phẩm active, `inStock=1`. Các size 6 / 8 / 10 cm giá 45.000 / 55.000 / 65.000 VND, tồn 20 / 10 / 0. Chỉ 10 cm cho preorder.
- `Product.main_image` và JSON `images` trong `backend/apps/catalog/models.py:47–96` tham chiếu ba JPEG cục bộ `keychain-the-bai-3d-render.jpg`, `keychain-the-bai-front-back.jpg`, `keychain-the-bai-detail.jpg`. `ProductVariant` giữ giá, SKU và stock.

## Từ Hero đến Canvas

1. `frontend/app/product/[productSlug]/page.tsx:12–27` gọi `productService.getBySlug`. Chỉ khi slug cũ `moc-khoa-3d-the-bai` trả 404 mới redirect đến slug trên. Slug lạ khác vào `notFound()`. Lỗi kết nối được ném tiếp.
2. `GET /api/slugs/{slug}` → `backend/apps/catalog/urls.py:9` → `views.py:150–168 Slug.get` → `queries.py:54–75`. Query lọc Product active, tải category/merchant và variants, dựng dict bằng `product_data`, lọc variants ẩn. Không có cột tryOn. Phải khớp tên ảnh render trong mainImage hoặc gallery sau bỏ dấu / đầu, chấp nhận thêm tiền tố `images/products/`. Không dựa vào `arEnabled`, stock hoặc slug cố định. Phần trả về đã đọc từ HTTP 200

```json
{"tryOn":{"source":"/keychain-the-bai-3d-render.jpg","sizes":[{"length":6,"width":2},{"length":8,"width":2.6},{"length":10,"width":3.2}]}}
```

3. `frontend/components/ProductDetailClient.tsx:21–50` chỉ mount `KeychainTryOn` khi có `product.tryOn`. `KeychainTryOn.tsx:85–130,132–221,274–317,507–525` tải ảnh cùng origin, quản lý stream, tải ảnh người dùng, vẽ Canvas và tải PNG. `tryOnCanvas.ts:13–28` cắt mặt trước bằng Path2D trên render 246 × 310. Dùng sai ảnh cùng tên sẽ lệch mặt nạ.
4. `tryOnCanvas.ts:92–103` nạp `@mediapipe/tasks-vision`, FilesetResolver từ `/vision`, mode IMAGE, một tay. JS ước lượng chiều dài cổ tay đến đầu ngón giữa, khi chưa có điểm dùng khoảng 65% chiều cao vùng ảnh hoặc chỉnh tay. 1:1 là so sánh theo vật mẫu. Không cam kết kích thước vật lý màn hình hay độ chính xác đo.
5. `onSelect` cập nhật selectedVariant ở component cha, `SingleProductDynamicFields.tsx:176–228` kiểm variant rồi đưa vào Zustand. Python cấp dữ liệu và kiểm kho khi checkout. MediaPipe và Canvas chạy ở trình duyệt, không thấy request gửi khung hình tới Django.

## Bằng chứng mới

|Nguồn|Phép kiểm|Kết quả|
|---|---|---|
|Documentation|`docs/migration/13-feature-regression.md`|Dùng để lập ca kiểm, chưa chứng minh máy hiện tại|
|Browser E2E|`node docs/api/catalog-try-on.cjs` từ root bản sao|PASS Hero, popup, mô phỏng NotAllowedError, bật/tắt camera giả, từ chối TXT, nhận JPEG, chỉnh tay và vị trí, tải PNG, 1:1, đổi chiều cao, ẩn/hiện thước, đủ 5 vật, chọn 10 cm → đóng và 65.000, slug lạ|
|Browser E2E bổ sung|Chặn request trình duyệt ngoài localhost, dùng ảnh front-back, đọc file thực|PNG có chữ ký 89504e470d0a1a0a, xem trực tiếp thấy thẻ và vòng treo chồng lên ảnh bàn tay. Chọn 8 cm → thêm 1 dòng 55.000. Không chỉ kiểm tên file|
|Network|`vision_wasm_internal.js`, `vision_wasm_internal.wasm`, `hand_landmarker.task`|Cả ba 200. Console có INFO XNNPACK qua kênh error, không thấy lỗi tải model. Không có lỗi CORS ảnh demo|

## Chuẩn bị và dự phòng

`frontend/public/vision/hand_landmarker.task` có sẵn 7.819.105 byte. `frontend/scripts/vision-assets.cjs:1–2` chạy bởi predev/prebuild, chép JS/WASM và bản nosimd từ npm. Cần mạng khi tải dependencies, Prisma engines và có thể khi Next biên dịch font Inter (`app/layout.tsx:2,12`). Sau khi cài và làm nóng trang, model và ảnh mẫu không cần CDN. Chưa thử khởi động nguội khi máy ngắt mạng.

Trước buổi demo mở URL chuẩn, chọn **Ướm thử Camera → Tải ảnh nền**, dùng JPEG thứ hai ở trên. Chọn Bàn tay hoặc Chìa khóa, chỉnh tay và xuất PNG. Chọn 6 hoặc 8 cm để thấy trừ kho. Nếu lỗi, kiểm tra API slug trước, rồi kiểm 200 tại `/keychain-the-bai-3d-render.jpg` và `/vision/hand_landmarker.task`, chạy lại predev nếu thiếu WASM. Nếu model lỗi, thử ghim thủ công. Không cần viết lại module.

**Kiểm camera thủ công khi chủ máy đồng ý**. Mở localhost bằng Edge, đóng ứng dụng đang giữ camera. Từ chối một lần và kiểm nút tải ảnh. Đặt lại quyền trang, tự bấm Bật camera, cho phép, đưa bàn tay đủ sáng vào khung, quan sát thẻ di chuyển và đổi tỷ lệ. Bấm Tắt, đóng popup và kiểm đèn camera tắt. Không dùng ảnh riêng tư. Nếu quyền bị khóa, quay về JPEG ngay.
