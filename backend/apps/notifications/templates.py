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
        "Nhập email hoặc số điện thoại đặt hàng để mở đơn, sau đó chọn thanh toán VietQR. Kiểm tra mã đơn và số tiền trước khi chuyển.",
    ),
    "PAYMENT_SUCCESS": (
        "Thanh toán thành công cho đơn hàng #{}",
        "Craft3D đã nhận được thanh toán của bạn. Vui lòng không chuyển khoản lần nữa.",
    ),
    "ORDER_CONFIRMED": (
        "Đơn hàng #{} đã được xác nhận",
        "Craft3D sẽ chuẩn bị sản phẩm theo thông tin bạn đã chọn.",
    ),
    "ORDER_PROCESSING": (
        "Đơn hàng #{} đang được in 3D",
        "Xưởng đang in và hoàn thiện sản phẩm. Craft3D sẽ báo khi bàn giao cho đơn vị vận chuyển.",
    ),
    "ORDER_COD": (
        "Đơn hàng #{} đã chuyển sang COD",
        "Bạn sẽ thanh toán khi nhận hàng. Vui lòng bỏ qua hướng dẫn chuyển khoản trước đó.",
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
        '<tr><td style="padding:8px 0">{} {} {}</td><td>× {}</td>'
        '<td align="right" style="white-space:nowrap">{}</td></tr>',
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
    label = (
        "Xác minh đơn để thanh toán VietQR"
        if event == "PAYMENT_INSTRUCTIONS"
        else "Xem đơn hàng"
    )
    html = format_html(
        '<div lang="vi" style="max-width:600px;margin:auto;font:15px/1.6 Arial;color:#1e2229;'
        'border:1px solid #e7e5e4;border-radius:16px;overflow:hidden">'
        '<div style="background:#1e2229;color:white;text-align:center;padding:20px;font-size:23px">'
        '<strong>CRAFT<span style="color:#fa896c">3D</span></strong></div>'
        '<div style="padding:24px"><h2 style="font-size:19px">{}</h2>'
        '<p>Chào {},</p><p>{}</p><table style="width:100%;font-size:14px">{}</table>'
        '<p>Phí giao hàng: {}</p><div style="padding:16px;background:#fdf2ee;'
        'border-radius:12px;text-align:center">Tổng giá trị đơn hàng<br>'
        '<strong style="color:#b6482d;font-size:22px">{}</strong></div>'
        '<p style="text-align:center;margin:24px 0"><a href="{}" style="display:inline-block;'
        "background:#305fe4;color:#fff;text-decoration:none;padding:12px 18px;"
        'border-radius:10px;font-weight:bold">{}</a></p>'
        '<p style="font-size:13px;color:#52525b">Khi tra cứu, hãy dùng email hoặc số điện thoại '
        "đã đặt hàng. Bạn chỉ cần thanh toán một lần.</p></div></div>",
        title.format(order.order_code),
        order.full_name or order.name,
        description,
        lines,
        vnd(order.shipping_fee),
        vnd(order.total),
        url,
        label,
    )
    return subject, str(html)
