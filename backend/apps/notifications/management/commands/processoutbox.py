"""Process committed email events."""

from argparse import ArgumentParser
from time import sleep

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.notifications.worker import OutboxWorker


class Command(BaseCommand):
    help = "Send queued messages. Use --once for a single batch."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--interval", type=int, default=5)
        parser.add_argument("--limit", type=int, default=20)

    def handle(self, *args, **opts) -> None:
        worker = OutboxWorker()
        while True:
            close_old_connections()
            count = worker.process(opts["limit"])
            if count or opts["once"]:
                self.stdout.write(f"Processed successfully: {count}")
            if opts["once"]:
                break
            sleep(max(1, opts["interval"]))
