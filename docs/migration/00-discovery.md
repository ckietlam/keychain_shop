# Khảo sát API Express trước khi chuyển sang Django

Tài liệu này ghi lại cấu trúc của phiên bản Express lưu trong lịch sử Git.

Nguồn server/app.js:54–207, server/routes và server/controllers (tên file .js trong bảng). Mỗi dòng là một phương thức đăng ký, bỏ dấu / cuối. Không đếm HEAD/OPTIONS tự sinh, wildcard 404 hay wishlist bị tắt. Cột cuối dẫn tới chi tiết theo hàm ở bảng kế tiếp.

G cho cả Guest, User và Admin. A cần admin qua checkIsAdmin. I cần requireInternalUser với danh tính DB. K cần khóa IPN. D cần thông tin đối chiếu. Mọi dòng qua security headers, request ID, security/request/error logger, generalLimiter 300/15 phút, JSON, CORS và fileUpload. Middleware phụ theo tiền tố ghi riêng. Theo server/middleware/rateLimiter.js, U quản lý user, O đơn, F upload và H auth đều 300/15 phút theo IP, H bỏ lượt thành công. S tìm kiếm 300/phút, L lookup 30/15 phút. Quá hạn 429. requireAdmin và requireInternalUser có thể trả 401, lỗi xác thực nội bộ có thể trả 500. registerLimiter 20/giờ không gắn. /rate-limit-info hiển thị 100/5/3/10/30/15 như giả thuyết nhưng sai thực thi. Các alias admin không tự thừa hưởng limiter tiền tố thường.


|Method và URL|Router|Middleware phụ|Quyền thực tế|Controller|
|---|---|---|---|---|
|GET /api/products|products|—|G, mode admin cần A|products.getAllProducts|
|POST /api/products|products|—|A|products.createProduct|
|GET /api/products/:id|products|—|G, bản admin cần A|products.getProductById|
|PUT /api/products/:id|products|—|A|products.updateProduct|
|DELETE /api/products/:id|products|—|A|products.deleteProduct|
|GET /api/categories|category|—|G|category.getAllCategories|
|POST /api/categories|category|—|A|category.createCategory|
|GET /api/categories/:id|category|—|G|category.getCategory|
|PUT /api/categories/:id|category|—|A|category.updateCategory|
|DELETE /api/categories/:id|category|—|A|category.deleteCategory|
|GET /api/images/:id|productImages|F|G|productImages.getSingleProductImages|
|POST /api/images|productImages|F requireAdmin|A|productImages.createImage|
|PUT /api/images/:id|productImages|F requireAdmin|A|productImages.updateImage|
|DELETE /api/images/:id|productImages|F requireAdmin|A|productImages.deleteImage|
|POST /api/main-image|mainImages|F requireAdmin|A|mainImages.uploadMainImage|
|POST /api/customer-images|customerImages|uploadLimiter requireInternalUser|I|customerImages.uploadCustomerImage|
|GET /api/customer-images/stream|customerImages|requireInternalUser|I|customerImages.streamCustomerImage|
|POST /api/users/forgot-password|users|U authLimiter|G|users.forgotPassword|
|POST /api/users/reset-password|users|U authLimiter|G|users.resetPassword|
|GET /api/users|users|U|A|users.getAllUsers|
|POST /api/users|users|U|G, role tùy chọn cần A|users.createUser|
|GET /api/users/:id|users|U|G|users.getUser|
|PUT /api/users/:id|users|U|G, role cần A|users.updateUser|
|DELETE /api/users/:id|users|U|A|users.deleteUser|
|GET /api/users/email/:email|users|U H|G|users.getUserByEmail|
|GET /api/search|search|S|G|search.searchProducts|
|GET /api/orders|customer_orders|O|A|customer_orders.getAllOrders|
|POST /api/orders|customer_orders|O|Email tồn tại hoặc A|customer_orders.createCustomerOrder|
|GET /api/orders/my-orders|customer_orders|O requireInternalUser|I|customer_orders.getMyOrders|
|POST /api/orders/lookup|customer_orders|O L|D|customer_orders.lookupCustomerOrder|
|GET /api/orders/:id|customer_orders|O|D|customer_orders.getCustomerOrder|
|PUT /api/orders/:id|customer_orders|O|A|customer_orders.updateCustomerOrder|
|DELETE /api/orders/:id|customer_orders|O|G, luôn 400|customer_orders.deleteCustomerOrder|
|GET /api/admin/orders/stats|admin_orders|requireAdmin|A|admin_orders.getAdminOrderStats|
|GET /api/admin/orders|admin_orders|requireAdmin|A|admin_orders.getAdminOrders|
|GET /api/admin/orders/:id|admin_orders|requireAdmin|A|admin_orders.getAdminOrderDetail|
|PATCH /api/admin/orders/:id/status|admin_orders|requireAdmin|A|admin_orders.updateAdminOrderStatus|
|POST /api/admin/orders/:id/notes|admin_orders|requireAdmin|A|admin_orders.saveAdminOrderNotes|
|POST /api/admin/orders/:id/resend-email|admin_orders|requireAdmin|A|admin_orders.resendAdminOrderEmail|
|GET /api/admin/products|products|—|G, mode admin cần A|products.getAllProducts|
|POST /api/admin/products|products|—|A|products.createProduct|
|GET /api/admin/products/:id|products|—|G, bản admin cần A|products.getProductById|
|PUT /api/admin/products/:id|products|—|A|products.updateProduct|
|DELETE /api/admin/products/:id|products|—|A|products.deleteProduct|
|GET /api/admin/images/:id|productImages|—|G|productImages.getSingleProductImages|
|POST /api/admin/images|productImages|requireAdmin|A|productImages.createImage|
|PUT /api/admin/images/:id|productImages|requireAdmin|A|productImages.updateImage|
|DELETE /api/admin/images/:id|productImages|requireAdmin|A|productImages.deleteImage|
|GET /api/admin/categories|category|—|G|category.getAllCategories|
|POST /api/admin/categories|category|—|A|category.createCategory|
|GET /api/admin/categories/:id|category|—|G|category.getCategory|
|PUT /api/admin/categories/:id|category|—|A|category.updateCategory|
|DELETE /api/admin/categories/:id|category|—|A|category.deleteCategory|
|GET /api/admin/merchants|merchant|—|G|merchant.getAllMerchants|
|GET /api/admin/merchants/:id|merchant|—|G|merchant.getMerchantById|
|POST /api/admin/merchants|merchant|requireAdmin|A|merchant.createMerchant|
|PUT /api/admin/merchants/:id|merchant|requireAdmin|A|merchant.updateMerchant|
|DELETE /api/admin/merchants/:id|merchant|requireAdmin|A|merchant.deleteMerchant|
|POST /api/admin/users/forgot-password|users|authLimiter|G|users.forgotPassword|
|POST /api/admin/users/reset-password|users|authLimiter|G|users.resetPassword|
|GET /api/admin/users|users|—|A|users.getAllUsers|
|POST /api/admin/users|users|—|G, role tùy chọn cần A|users.createUser|
|GET /api/admin/users/:id|users|—|G|users.getUser|
|PUT /api/admin/users/:id|users|—|G, role cần A|users.updateUser|
|DELETE /api/admin/users/:id|users|—|A|users.deleteUser|
|GET /api/admin/users/email/:email|users|—|G|users.getUserByEmail|
|POST /api/admin/bulk-upload|bulkUpload|requireAdmin|A|bulkUpload.uploadCsvAndCreateBatch|
|GET /api/admin/bulk-upload|bulkUpload|requireAdmin|A|bulkUpload.listBatches|
|GET /api/admin/bulk-upload/:batchId|bulkUpload|requireAdmin|A|bulkUpload.getBatchDetail|
|PUT /api/admin/bulk-upload/:batchId|bulkUpload|requireAdmin|A|bulkUpload.updateBatchItems|
|DELETE /api/admin/bulk-upload/:batchId|bulkUpload|requireAdmin|A|bulkUpload.deleteBatch|
|POST /api/payments/sepay/checkout-session|payments|—|D|payments.createCheckoutSession|
|POST /api/payments/sepay/ipn|payments|—|K|payments.handleSepayIpn|
|GET /api/payments/sepay/status/:orderCode|payments|—|G|payments.getPaymentStatus|
|GET /api/order-product|customer_order_product|O requireAdmin|A|customer_order_product.getAllProductOrders|
|POST /api/order-product|customer_order_product|O requireAdmin|A|customer_order_product.createOrderProduct|
|GET /api/order-product/:id|customer_order_product|O requireAdmin|A|customer_order_product.getProductOrder|
|PUT /api/order-product/:id|customer_order_product|O requireAdmin|A|customer_order_product.updateProductOrder|
|DELETE /api/order-product/:id|customer_order_product|O requireAdmin|A|customer_order_product.deleteProductOrder|
|GET /api/slugs/:slug|slugs|—|G|slugs.getProductBySlug|
|GET /api/variants/product/:productId|variants|—|G|variants.getVariantsByProductId|
|POST /api/variants/check-stock|variants|—|G|variants.checkVariantStock|
|GET /api/variants/:id|variants|—|G|variants.getVariantById|
|GET /api/notifications/:userId/unread-count|notifications|—|G|notificationController.getUnreadCount|
|GET /api/notifications/:userId|notifications|—|G|notificationController.getUserNotifications|
|POST /api/notifications|notifications|—|G|notificationController.createNotification|
|POST /api/notifications/mark-read|notifications|—|G|notificationController.bulkMarkAsRead|
|DELETE /api/notifications/bulk|notifications|—|G|notificationController.bulkDeleteNotifications|
|PUT /api/notifications/:id|notifications|—|G|notificationController.updateNotification|
|DELETE /api/notifications/:id|notifications|—|G|notificationController.deleteNotification|
|GET /api/merchants|merchant|—|G|merchant.getAllMerchants|
|GET /api/merchants/:id|merchant|—|G|merchant.getMerchantById|
|POST /api/merchants|merchant|requireAdmin|A|merchant.createMerchant|
|PUT /api/merchants/:id|merchant|requireAdmin|A|merchant.updateMerchant|
|DELETE /api/merchants/:id|merchant|requireAdmin|A|merchant.deleteMerchant|
|POST /api/bulk-upload|bulkUpload|F requireAdmin|A|bulkUpload.uploadCsvAndCreateBatch|
|GET /api/bulk-upload|bulkUpload|F requireAdmin|A|bulkUpload.listBatches|
|GET /api/bulk-upload/:batchId|bulkUpload|F requireAdmin|A|bulkUpload.getBatchDetail|
|PUT /api/bulk-upload/:batchId|bulkUpload|F requireAdmin|A|bulkUpload.updateBatchItems|
|DELETE /api/bulk-upload/:batchId|bulkUpload|F requireAdmin|A|bulkUpload.deleteBatch|
|GET /health|app:174|—|G|200 {status,timestamp,rateLimiting,requestId}|
|GET /rate-limit-info|app:184|—|G|200 {general,auth,register,upload,search,orders,wishlist,products,requestId}|

Tổng 102 dòng. Bảng dưới trích tên biến đầu vào, mã HTTP và biểu thức JSON từ từng hàm. Xem thêm tham số đường dẫn ở trên. Mặc định json là 200, lỗi ngoài dự kiến có thể 500. Mã động, biến kết quả, validator và nhánh stream cần đối chiếu khi chạy. Lỗi có cả tiếng Anh, tiếng Việt, có thể chỉ có error. Không giả định luôn có details.


|Hàm và dòng|Đầu vào|HTTP tường minh|JSON hoặc thao tác trả về|
|---|---|---|---|
|getAllProducts products:149|query.mode, query.page , filters (price, rating, category, inStock, outOfStock), sort|401|{error, details} / json adminProducts / json products|
|createProduct products:364|body merchantId, slug, title, mainImage, price, description, manufacturer, categoryId, inStock, isCustomizable, maxCustomTextLength, arEnabled, glbUrl, usdzUrl, shopeeUrl, tiktokUrl, isActive,|401, 400, 201|json product|
|getProductById products:603|params, query.mode id|400, 404, 200|json product|
|updateProduct products:440|params, body id , merchantId, slug, title, mainImage, price, rating, description, manufacturer, categoryId, inStock, isCustomizable, maxCustomTextLength, arEnabled, glbUrl, usdzUrl, shopeeUrl, tiktokUrl, isActive,|401, 400, 404, 200|json updatedProduct|
|deleteProduct products:520|params id|401, 400, 404, 204|send|
|getAllCategories category:125|—|—|json categories|
|createCategory category:5|body name|401, 400, 201|json category|
|getCategory category:105|params id|400, 404, 200|json category|
|updateCategory category:25|params, body id , name|401, 400, 404, 200|json updatedCategory|
|deleteCategory category:64|params id|401, 400, 404, 204|send|
|getSingleProductImages productImages:100|params id|400, 200, 500|{error} / json images|
|createImage productImages:119|body productID, image, variantId, alt, sortOrder|400, 404, 201, 500|{error} / json createdImage|
|updateImage productImages:164|params, body id , productID, image, variantId, alt, sortOrder|400, 404, 200, 500|{error} / json updatedImage|
|deleteImage productImages:226|params id|400, 404, 204, 500|{error} / send|
|uploadMainImage mainImages:4|files, files.uploadedFile|400, 200, 500|{error} / {message, url, key, storageDriver, visibility, mimeType, size}|
|uploadCustomerImage customerImages:19|body?.productId, files, files.uploadedFile|401, 400, 404, 403, 201, 500|{error} / {message, key, reference, storageDriver, visibility, mimeType, size}|
|streamCustomerImage customerImages:89|query?.key, query?.reference|400, 403, 500|{error} / end / pipe res|
|forgotPassword users:245|body?.email|400, 200|{message}|
|resetPassword users:305|body token, newPassword|400, 200|{message}|
|getAllUsers users:16|—|401|json usersWithoutPasswords|
|createUser users:28|body email, password, role|400, 201|json excludePassword(user|
|getUser users:147|params id|400, 404, 200|json excludePassword(user|
|updateUser users:64|params, body id , email, password, role|400, 404, 403, 200|json excludePassword(updatedUser|
|deleteUser users:117|params id|401, 400, 404, 204|send|
|getUserByEmail users:168|params email|400, 404, 200|json excludePassword(user|
|searchProducts search:3|query, query.page, query.limit, query.format query|400, 500|{error} / {products, pagination, page, limit, total, totalPages} / json products|
|getAllOrders customer_orders:749|query.page, query.limit, query status, paymentStatus, query|401, 500|{error, details} / {orders, pagination, page, limit, total, totalPages}|
|createCustomerOrder customer_orders:57|body, body.userId item.productId, item.quantity, item.variantId, item.customText, item.customFont, item.customColor, item.claspType, item.customQrUrl, item.customImageUrl, orderData.name, orderData.lastname, orderData.fullName, orderData.email, orderData.phone, orderData.province, orderData.district, orderData.ward, orderData.addressDetail, orderData.company, orderData.apartment, orderData.postalCode, orderData.city, orderData.country, orderData.adress, orderData.paymentMethod, orderData.paymentStatus, orderData.items, orderData.status, orderData.orderNotice, Idempotency-Key hoặc body.idempotencyKey|400, 401, 409, 403, 201|201 {id, orderCode, subtotal, shippingFee, total, status, paymentMethod, paymentStatus, checkoutSession, message} / json executionResult.body / {error, details} / {error, details, field, message}|
|getMyOrders customer_orders:1066|—|401, 200, 500|{error, details} / {orders}|
|lookupCustomerOrder customer_orders:650|body orderCode, email, phone|400, 404, 200, 500|{error, details} / json order|
|getCustomerOrder customer_orders:551|params, query.email, headers["x-user-email"], query.phone id|400, 404, 403, 200, 500|{error, details} / json order|
|updateCustomerOrder customer_orders:870|params, body id , status, paymentStatus, orderNotice, note, changedBy|401, 400, 404, 200, 500|{error, details} / {error, details, newStatus} / json updatedOrder|
|deleteCustomerOrder customer_orders:1054|—|400|{error, details}|
|getAdminOrderStats admin_orders:185|query dateRange, startDate, endDate|200, 500|{total, pending, pendingPayment, paid, confirmed, processing, shipped, delivered, cancelled, totalRevenue} / {error, details}|
|getAdminOrders admin_orders:85|query.page, query.limit, query status, paymentStatus, paymentMethod, q, query, dateRange, startDate, endDate|200, 500|{orders, pagination, page, limit, total, totalPages} / {error, details}|
|getAdminOrderDetail admin_orders:251|params id|400, 404, 200, 500|{error} / {error, details} / {emailLogs}|
|updateAdminOrderStatus admin_orders:322|params, body, headers['x-user-email'] id , status, note, trackingCode, carrier, reason|400, 404, 200, 500|{error, details} / {error, details, newStatus} / {success, message, order} / {success, message, newStatus, order}|
|saveAdminOrderNotes admin_orders:519|params, body, headers['x-user-email'] id , note, internalNotes|400, 404, 200, 500|{error} / {success, message, internalNotes} / {error, details}|
|resendAdminOrderEmail admin_orders:576|params, body, headers['x-user-email'] id , outboxId, eventType|400, 404, 200, 500|{error} / {success, message, result} / {success, message, type, result} / {error, details, type, PAYMENT_INSTRUCTIONS, PAYMENT_SUCCESS, ORDER_CONFIRMED, ORDER_SHIPPED, ORDER_DELIVERED} / {success, message, type, queueResult} / {error, details}|
|getAllMerchants merchant:3|—|500|json merchants / {error}|
|getMerchantById merchant:17|params id|404, 500|{error} / json merchant|
|createMerchant merchant:40|body name, email, phone, address, description, status|201, 500|json merchant / {error}|
|updateMerchant merchant:62|params, body id , name, email, phone, address, description, status|500|json merchant / {error}|
|deleteMerchant merchant:88|params id|400, 204, 500|{error} / send|
|uploadCsvAndCreateBatch bulkUpload:14|files, body, files?.file|400, 201|{batchId, status, validationErrors}|
|listBatches bulkUpload:87|—|—|{batches}|
|getBatchDetail bulkUpload:129|params batchId|400, 404|{batch, items}|
|updateBatchItems bulkUpload:147|params, body batchId , items|400|{updatedCount, items}|
|deleteBatch bulkUpload:164|params, query.deleteProducts batchId|400, 404, 409, 200|{success, message, deletedProducts} / {success, message}|
|createCheckoutSession payments:18|body, query.email, headers['x-user-email'], query.phone orderCode, email, phone|400, 404, 403, 200, 500|{error, details} / {status, orderCode, message} / json session|
|handleSepayIpn payments:107|body|401, 400, 404, 200, 500|{error, message} / {error} / {error, orderCode} / {success, message, notificationType} / {error, expected, received} / {success, message} / {success, warning, message} / {success, message, orderCode} / {error, details}|
|getPaymentStatus payments:320|params orderCode|400, 404, 200, 500|{error} / json order|
|getAllProductOrders customer_order_product:193|—|—|json groupedOrders|
|createOrderProduct customer_order_product:4|body customerOrderId, productId, variantId, quantity, customText, customFont, customQrUrl|400, 404, 201|json orderProduct|
|getProductOrder customer_order_product:170|params id|400, 404, 200|json order|
|updateProductOrder customer_order_product:110|params, body id , customerOrderId, productId, quantity|400, 404|json updatedOrder|
|deleteProductOrder customer_order_product:147|params id|400, 404, 204|send|
|getProductBySlug slugs:9|params slug|400, 404, 200|json product|
|getVariantsByProductId variants:8|params productId|400, 404, 200|json variants|
|checkVariantStock variants:83|body variantId, quantity, items|400, 200|{available, items}|
|getVariantById variants:42|params id|400, 404, 200|json variant|
|getUnreadCount notificationController:250|params userId|500|{unreadCount} / {error}|
|getUserNotifications notificationController:6|params, query userId , type, isRead, search, page = 1, limit = 10, sortBy = 'createdAt', sortOrder = 'desc'|500|{notifications, total, page} / {error}|
|createNotification notificationController:77|body userId, title, message, type, priority = 'NORMAL', metadata|400, 404, 201, 500|{error, title, message} / {error} / json notification|
|bulkMarkAsRead notificationController:157|body notificationIds, userId|400, 500|{error} / {message, updatedCount}|
|bulkDeleteNotifications notificationController:218|body notificationIds, userId|400, 500|{error} / {message, deletedCount}|
|updateNotification notificationController:130|params, body id , isRead|400, 404, 500|{error} / json notification|
|deleteNotification notificationController:190|params, body id , userId|404, 500|{error} / {message}|
