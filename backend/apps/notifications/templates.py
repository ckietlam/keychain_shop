"""Transactional templates. Interpolated values are escaped by format_html."""

from urllib.parse import urlencode

from django.conf import settings
from django.utils.html import format_html, format_html_join

TEMPLATES = {
    "ORDER_CONFIRMATION": (
        "Xác nhận đơn hàng #{}",
        "Craft3D đã nhận đơn hàng. Vui lòng kiểm tra sản phẩm và nội dung cá nhân hóa.",
    ),
    "PAYMENT_INSTRUCTIONS": (
        "Hướng dẫn thanh toán đơn hàng #{}",
        "Mở chi tiết đơn hàng và chọn thanh toán VietQR. Kiểm tra đúng mã đơn và số tiền trước khi chuyển khoản.",
    ),
    "PAYMENT_SUCCESS": (
        "Thanh toán thành công cho đơn hàng #{}",
        "Craft3D đã nhận được thanh toán của bạn. Vui lòng không chuyển khoản lần nữa.",
    ),
    "ORDER_CONFIRMED": (
        "Đơn hàng #{} đã được xác nhận",
        "Craft3D sẽ chuẩn bị sản phẩm theo thông tin bạn đã chọn.",
    ),
    "ORDER_SHIPPED": (
        "Đơn hàng #{} đang trên đường giao đến bạn",
        "Đơn vị vận chuyển đã nhận hàng. Vui lòng để ý điện thoại khi nhận hàng.",
    ),
    "ORDER_DELIVERED": (
        "Đơn hàng #{} đã được giao thành công",
        "Cảm ơn bạn đã chọn Craft3D. Nếu có vấn đề, hãy liên hệ cửa hàng kèm mã đơn.",
    ),
    "ORDER_CANCELLED": (
        "Thông báo hủy đơn hàng #{}",
        "Đơn hàng đã hủy. Nếu bạn đã thanh toán, cửa hàng sẽ đối soát và liên hệ về việc hoàn tiền.",
    ),
}


def vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " VND"


def render(order, event: str) -> tuple[str, str]:
    title, description = TEMPLATES[event]
    subject = "[Craft3D] " + title.format(order.order_code)
    lines = format_html_join(
        "",
        "<tr><td>{} {} {}</td><td>× {}</td><td>{}</td></tr>",
        (
            (
                line.product_title,
                line.size_label or "",
                line.custom_text or "",
                line.quantity,
                vnd(line.quantity * (line.unit_price + line.customization_fee)),
            )
            for line in order.products.all()
        ),
    )
    query = urlencode({"code": order.order_code})
    url = f"{settings.FRONTEND_URL.rstrip('/')}/order-lookup?{query}"
    html = format_html(
        '<div lang="vi" style="max-width:600px;margin:auto;font-family:Arial;color:#24343b"><h2>{}</h2><p>Chào {},</p><p>{}</p><table style="width:100%">{}</table><p>Phí giao hàng: {}</p><p><strong>Tổng cộng: {}</strong></p><a href="{}">Xem đơn hàng</a></div>',
        subject,
        order.full_name or order.name,
        description,
        lines,
        vnd(order.shipping_fee),
        vnd(order.total),
        url,
    )
    return subject, str(html)
