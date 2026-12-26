# API và phân quyền

Ma trận dùng cho bộ kiểm thử trong `tests/api`. Xem [khác biệt giữa Express và Django](divergences.md) để tra cứu các thay đổi về quyền và điều kiện nghiệp vụ.

|Phương thức và URL|Cũ|Guest|User|Admin|Điều kiện|
|---|---|---|---|---|---|
|GET /api/products|G, mode admin cần A|Có|Có|Có|Chỉ admin xem bản quản trị|
|POST /api/products|A|Không|Không|Có|Admin|
|GET /api/products/:id|G, bản admin cần A|Có|Có|Có|Chỉ admin xem bản quản trị|
|PUT /api/products/:id|A|Không|Không|Có|Admin|
|DELETE /api/products/:id|A|Không|Không|Có|Admin|
|GET /api/categories|G|Có|Có|Có|—|
|POST /api/categories|A|Không|Không|Có|Admin|
|GET /api/categories/:id|G|Có|Có|Có|—|
|PUT /api/categories/:id|A|Không|Không|Có|Admin|
|DELETE /api/categories/:id|A|Không|Không|Có|Admin|
|GET /api/images/:id|G|Có|Có|Có|—|
|POST /api/images|A|Không|Không|Có|Admin|
|PUT /api/images/:id|A|Không|Không|Có|Admin|
|DELETE /api/images/:id|A|Không|Không|Có|Admin|
|POST /api/main-image|A|Không|Không|Có|Admin|
|POST /api/customer-images|I|Không|Chủ|Chủ|Cần danh tính|
|GET /api/customer-images/stream|I|Không|Chủ|Chủ|Admin có danh tính được đọc chéo|
|POST /api/users/forgot-password|G|Có|Có|Có|—|
|POST /api/users/reset-password|G|Có|Có|Có|Token reset hợp lệ|
|GET /api/users|A|Không|Không|Có|Admin|
|POST /api/users|G, role tùy chọn cần A|Có|Có|Có|Chỉ admin gán role|
|GET /api/users/:id|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|PUT /api/users/:id|G, role cần A|Không|Chủ|Có|Role chỉ admin, đổi mật khẩu cần xác minh|
|DELETE /api/users/:id|A|Không|Không|Có|Admin|
|GET /api/users/email/:email|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|GET /api/search|G|Có|Có|Có|—|
|GET /api/orders|A|Không|Không|Có|Admin|
|POST /api/orders|Email tồn tại hoặc A|Có|Có|Có|Khách không gắn userId|
|GET /api/orders/my-orders|I|Không|Chủ|Chủ|Cần danh tính|
|POST /api/orders/lookup|D|Đối chiếu|Chủ hoặc đối chiếu|Có|Giới hạn tần suất|
|GET /api/orders/:id|D|Đối chiếu|Chủ hoặc đối chiếu|Có|Giới hạn tần suất|
|PUT /api/orders/:id|A|Không|Không|Có|Admin|
|DELETE /api/orders/:id|G, luôn 400|400|400|400|Chuyển CANCELLED|
|GET /api/admin/orders/stats|A|Không|Không|Có|Admin|
|GET /api/admin/orders|A|Không|Không|Có|Admin|
|GET /api/admin/orders/:id|A|Không|Không|Có|Admin|
|PATCH /api/admin/orders/:id/status|A|Không|Không|Có|Admin|
|POST /api/admin/orders/:id/notes|A|Không|Không|Có|Admin|
|POST /api/admin/orders/:id/resend-email|A|Không|Không|Có|Admin|
|GET /api/admin/products|G, mode admin cần A|Không|Không|Có|Admin|
|POST /api/admin/products|A|Không|Không|Có|Admin|
|GET /api/admin/products/:id|G, bản admin cần A|Không|Không|Có|Admin|
|PUT /api/admin/products/:id|A|Không|Không|Có|Admin|
|DELETE /api/admin/products/:id|A|Không|Không|Có|Admin|
|GET /api/admin/images/:id|G|Không|Không|Có|Admin|
|POST /api/admin/images|A|Không|Không|Có|Admin|
|PUT /api/admin/images/:id|A|Không|Không|Có|Admin|
|DELETE /api/admin/images/:id|A|Không|Không|Có|Admin|
|GET /api/admin/categories|G|Không|Không|Có|Admin|
|POST /api/admin/categories|A|Không|Không|Có|Admin|
|GET /api/admin/categories/:id|G|Không|Không|Có|Admin|
|PUT /api/admin/categories/:id|A|Không|Không|Có|Admin|
|DELETE /api/admin/categories/:id|A|Không|Không|Có|Admin|
|GET /api/admin/merchants|G|Không|Không|Có|Admin|
|GET /api/admin/merchants/:id|G|Không|Không|Có|Admin|
|POST /api/admin/merchants|A|Không|Không|Có|Admin|
|PUT /api/admin/merchants/:id|A|Không|Không|Có|Admin|
|DELETE /api/admin/merchants/:id|A|Không|Không|Có|Admin|
|POST /api/admin/users/forgot-password|G|Không|Không|Có|Admin|
|POST /api/admin/users/reset-password|G|Không|Không|Có|Admin|
|GET /api/admin/users|A|Không|Không|Có|Admin|
|POST /api/admin/users|G, role tùy chọn cần A|Không|Không|Có|Admin|
|GET /api/admin/users/:id|G|Không|Không|Có|Admin|
|PUT /api/admin/users/:id|G, role cần A|Không|Không|Có|Admin|
|DELETE /api/admin/users/:id|A|Không|Không|Có|Admin|
|GET /api/admin/users/email/:email|G|Không|Không|Có|Admin|
|POST /api/admin/bulk-upload|A|Không|Không|Có|Admin|
|GET /api/admin/bulk-upload|A|Không|Không|Có|Admin|
|GET /api/admin/bulk-upload/:batchId|A|Không|Không|Có|Admin|
|PUT /api/admin/bulk-upload/:batchId|A|Không|Không|Có|Admin|
|DELETE /api/admin/bulk-upload/:batchId|A|Không|Không|Có|Admin|
|POST /api/payments/sepay/checkout-session|D|Đối chiếu|Chủ hoặc đối chiếu|Có|Giới hạn tần suất|
|POST /api/payments/sepay/ipn|K|Không|Không|Không|Chỉ SePay|
|GET /api/payments/sepay/status/:orderCode|G|Đối chiếu|Chủ hoặc đối chiếu|Có|Giới hạn tần suất|
|GET /api/order-product|A|Không|Không|Có|Admin|
|POST /api/order-product|A|Không|Không|Có|Admin|
|GET /api/order-product/:id|A|Không|Không|Có|Admin|
|PUT /api/order-product/:id|A|Không|Không|Có|Admin|
|DELETE /api/order-product/:id|A|Không|Không|Có|Admin|
|GET /api/slugs/:slug|G|Có|Có|Có|—|
|GET /api/variants/product/:productId|G|Có|Có|Có|—|
|POST /api/variants/check-stock|G|Có|Có|Có|—|
|GET /api/variants/:id|G|Có|Có|Có|—|
|GET /api/notifications/:userId/unread-count|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|GET /api/notifications/:userId|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|POST /api/notifications|G|Không|Không|Có|Admin|
|POST /api/notifications/mark-read|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|DELETE /api/notifications/bulk|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|PUT /api/notifications/:id|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|DELETE /api/notifications/:id|G|Không|Chủ|Có|Kiểm chủ sở hữu|
|GET /api/merchants|G|Có|Có|Có|—|
|GET /api/merchants/:id|G|Có|Có|Có|—|
|POST /api/merchants|A|Không|Không|Có|Admin|
|PUT /api/merchants/:id|A|Không|Không|Có|Admin|
|DELETE /api/merchants/:id|A|Không|Không|Có|Admin|
|POST /api/bulk-upload|A|Không|Không|Có|Admin|
|GET /api/bulk-upload|A|Không|Không|Có|Admin|
|GET /api/bulk-upload/:batchId|A|Không|Không|Có|Admin|
|PUT /api/bulk-upload/:batchId|A|Không|Không|Có|Admin|
|DELETE /api/bulk-upload/:batchId|A|Không|Không|Có|Admin|
|GET /health|G|Có|Có|Có|—|
|GET /rate-limit-info|G|Có|Có|Có|—|
|POST /api/auth/register|Mới|Có|Có|Có|—|
|POST /api/auth/login|Mới|Có|Có|Có|—|
|GET /api/auth/me|Mới|Không|Chủ|Chủ|Cần danh tính|


Phiên NextAuth trong trình duyệt không tự chuyển thành JWT Django. Khi kiểm thử danh sách yêu thích, trang quản trị, thông báo, SePay và nhập CSV, cần kiểm tra thông tin xác thực của từng yêu cầu. Chỉ dùng khóa nội bộ ở phía máy chủ.

## Ánh xạ mã nguồn Express sang Django

|Nguồn trong legacy/express-server/|Đích trong backend/ hoặc xử lý|
|---|---|
|app.js|config/urls.py, settings và core/views.py|
|controllers/admin_orders.js|apps/orders/views/admin_orders.py và services/ cùng miền|
|controllers/bulkUpload.js|apps/catalog/views/bulk_upload.py và services/ cùng miền|
|controllers/category.js|apps/catalog/views/category.py và services/ cùng miền|
|controllers/customerImages.js|apps/catalog/views/customer_images.py và services/ cùng miền|
|controllers/customer_order_product.js|apps/orders/views/customer_order_product.py và services/ cùng miền|
|controllers/customer_orders.js|apps/orders/views/customer_orders.py và services/ cùng miền|
|controllers/mainImages.js|apps/catalog/views/main_images.py và services/ cùng miền|
|controllers/merchant.js|apps/catalog/views/merchant.py và services/ cùng miền|
|controllers/notificationController.js|apps/notifications/views/notification_controller.py và services/ cùng miền|
|controllers/payments.js|apps/payments/views/payments.py và services/ cùng miền|
|controllers/productImages.js|apps/catalog/views/product_images.py và services/ cùng miền|
|controllers/products.js|apps/catalog/views/products.py và services/ cùng miền|
|controllers/search.js|apps/catalog/views/search.py và services/ cùng miền|
|controllers/slugs.js|apps/catalog/views/slugs.py và services/ cùng miền|
|controllers/users.js|apps/accounts/views/users.py và services/ cùng miền|
|controllers/variants.js|apps/catalog/views/variants.py và services/ cùng miền|
|createAdminUser.js|apps/accounts/management/commands/createadmin.py|
|listUsers.js|apps/accounts/management/commands/listusers.py|
|makeUserAdmin.js|apps/accounts/management/commands/makeadmin.py|
|middleware/advancedRateLimiter.js|apps/core/throttles.py (chỉ phần có sử dụng)|
|middleware/auth.js|apps/core/authentication.py và permissions.py|
|middleware/rateLimiter.js|apps/core/throttles.py|
|middleware/requestLogger.js|apps/core/middleware.py|
|routes/admin_orders.js|apps/orders/urls.py nhóm admin_orders|
|routes/bulkUpload.js|apps/catalog/urls.py nhóm bulk_upload|
|routes/category.js|apps/catalog/urls.py nhóm category|
|routes/customerImages.js|apps/catalog/urls.py nhóm customer_images|
|routes/customer_order_product.js|apps/orders/urls.py nhóm customer_order_product|
|routes/customer_orders.js|apps/orders/urls.py nhóm customer_orders|
|routes/mainImages.js|apps/catalog/urls.py nhóm main_images|
|routes/merchant.js|apps/catalog/urls.py nhóm merchant|
|routes/notifications.js|apps/notifications/urls.py nhóm notifications|
|routes/payments.js|apps/payments/urls.py nhóm payments|
|routes/productImages.js|apps/catalog/urls.py nhóm product_images|
|routes/products.js|apps/catalog/urls.py nhóm products|
|routes/search.js|apps/catalog/urls.py nhóm search|
|routes/slugs.js|apps/catalog/urls.py nhóm slugs|
|routes/users.js|apps/accounts/urls.py nhóm users|
|routes/variants.js|apps/catalog/urls.py nhóm variants|
|routes/wishlist.js|Giữ tắt trong legacy|
|scripts/backup-database.js|apps/core/management/commands/backup_database.py|
|scripts/check-categories.js|apps/core/management/commands/check_categories.py|
|scripts/create-default-categories.js|apps/core/management/commands/create_default_categories.py|
|scripts/create-sample-notifications.js|apps/core/management/commands/create_sample_notifications.py|
|scripts/data-migration-phase1.js|apps/core/management/commands/import_legacy.py|
|scripts/generate-product-template.js|apps/core/management/commands/generate_product_template.py|
|scripts/migration-validator.js|apps/core/management/commands/migration_validator.py|
|scripts/restore-database.js|apps/core/management/commands/restore_database.py|
|scripts/sync-schema.js|Loại khỏi runtime, dùng migrate và kiểm mirror|
|scripts/test-auth-register-checkout.js|tests/integration/test_auth_register_checkout.py|
|scripts/test-connection.js|tests/integration/test_connection.py|
|scripts/test-email-and-admin.js|tests/integration/test_email_and_admin.py|
|scripts/test-migration-validator.js|tests/integration/test_migration_validator.py|
|scripts/test-phase1-security-concurrency.js|tests/integration/test_phase1_security_concurrency.py|
|scripts/test-phase2-apis.js|tests/integration/test_phase2_apis.py|
|scripts/test-phase2-product-images.js|tests/integration/test_phase2_product_images.py|
|scripts/test-phase4-azure.js|tests/integration/test_phase4_azure.py|
|scripts/test-phase4-storage.js|tests/integration/test_phase4_storage.py|
|scripts/test-phase5-product-images-storage.js|tests/integration/test_phase5_product_images_storage.py|
|scripts/test-phase6-customer-images.js|tests/integration/test_phase6_customer_images.py|
|scripts/test-sepay-and-guest.js|tests/integration/test_sepay_and_guest.py|
|scripts/verify-syntax.js|CI chạy ruff và manage.py check|
|services/bulkUploadService.js|apps/catalog/services/bulk_upload_service.py|
|services/email/emailOutboxService.js|apps/notifications/services/email_outbox_service.py|
|services/email/emailTemplates.js|apps/notifications/services/email_templates.py|
|services/emailService.js|apps/notifications/services/email_service.py|
|services/sepayService.js|apps/payments/providers/sepay_service.py|
|services/storage/azureBlobAdapter.js|apps/core/storage/azure_blob_adapter.py|
|services/storage/index.js|apps/core/storage/__init__.py|
|services/storage/localStorageAdapter.js|apps/core/storage/local_storage_adapter.py|
|services/storage/storageService.js|apps/core/storage/storage_service.py|
|test-db-connection.js|tests/integration/test_db_connection.py|
|test-logging.js|tests/integration/test_logging.py|
|tests/bulk-upload-smoketest.js|tests/legacy/test_bulk_upload_smoketest.py|
|tests/check-bulk-results.js|tests/legacy/test_check_bulk_results.py|
|tests/check-bulk-upload.js|tests/legacy/test_check_bulk_upload.py|
|tests/check-products-db.js|tests/legacy/test_check_products_db.py|
|tests/create-category.js|tests/legacy/test_create_category.py|
|tests/curl-test-command.js|tests/legacy/test_curl_test_command.py|
|tests/db-check.js|tests/legacy/test_db_check.py|
|tests/debug-bulk-upload.js|tests/legacy/test_debug_bulk_upload.py|
|tests/repro-bulk.js|tests/legacy/test_repro_bulk.py|
|tests/simple-server-test.js|tests/legacy/test_simple_server_test.py|
|tests/test-bulk-upload-endpoint.js|tests/legacy/test_bulk_upload_endpoint.py|
|tests/test-create-product.js|tests/legacy/test_create_product.py|
|tests/test-create-verify.js|tests/legacy/test_create_verify.py|
|tests/test-db-bulk.js|tests/legacy/test_db_bulk.py|
|tests/test-delete-batch.js|tests/legacy/test_delete_batch.py|
|tests/test-upload-direct.js|tests/legacy/test_upload_direct.py|
|utills/db.js|config/settings/base.py và Django ORM|
|utills/errorHandler.js|apps/core/exceptions.py|
|utills/fileValidation.js|apps/core/storage/validation.py|
|utills/idempotency.js|apps/core/idempotency.py|
|utills/insertDemoData.js|apps/core/management/commands/seed_demo.py|
|utills/notificationHelpers.js|apps/notifications/services/events.py|
|utills/validation.js|apps/orders/serializers.py và services/pricing.py|
|view-logs.js|scripts/view_logs.py|
