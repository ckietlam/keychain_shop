"""Process committed email events."""

from argparse import ArgumentParser
from time import sleep

from django.conf import settings
from django.core.mail import get_connection
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.utils.timezone import now

from apps.notifications.worker import OutboxWorker


class Command(BaseCommand):
    help = "Send queued messages. Use --once for a single batch."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--interval", type=int, default=5)
        parser.add_argument("--limit", type=int, default=20)
        parser.add_argument(
            "--check-smtp",
            action="store_true",
            help="Check the SMTP connection and login without sending mail.",
        )
        parser.add_argument(
            "--from-now",
            action="store_true",
            help="Only process messages created after this worker starts.",
        )

    def handle(self, *args, **opts) -> None:
        if "locmem" in settings.EMAIL_BACKEND:
            raise CommandError(
                "MOCK_EMAIL=true. Xem trước thư trong quản trị hoặc cấu hình SMTP trước khi gửi."
            )
        if settings.EMAIL_HOST == "smtp.gmail.com" and not (
            settings.EMAIL_HOST_USER
            and settings.EMAIL_HOST_PASSWORD
            and settings.MAIL_FROM_ADDRESS
            and not settings.MAIL_FROM_ADDRESS.endswith(".invalid")
        ):
            raise CommandError(
                "Kiểm tra MAIL_USERNAME, MAIL_PASSWORD và MAIL_FROM_ADDRESS cho Gmail."
            )
        if opts["check_smtp"]:
            if settings.EMAIL_BACKEND != "django.core.mail.backends.smtp.EmailBackend":
                raise CommandError("Chưa chọn SMTP làm dịch vụ gửi thư.")
            try:
                with get_connection(fail_silently=False):
                    pass
            except OSError as exc:
                raise CommandError(f"SMTP: {type(exc).__name__}") from None
            self.stdout.write("Kết nối SMTP thành công. Chưa gửi thư.")
            return
        since = now() if opts["from_now"] else None
        self.stdout.write(
            "Chỉ xử lý thư mới kể từ lúc khởi động."
            if since
            else "Xử lý cả thư cũ trong hàng đợi."
        )
        worker = OutboxWorker()
        while True:
            close_old_connections()
            count = worker.process(opts["limit"], since=since)
            if count or opts["once"]:
                self.stdout.write(f"Processed successfully: {count}")
            if opts["once"]:
                break
            sleep(max(1, opts["interval"]))
