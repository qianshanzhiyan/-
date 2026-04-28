"""按保留天数裁剪 SecurityAuditLog（建议由定时任务调用）。"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from users.models import SecurityAuditLog


class Command(BaseCommand):
    help = "删除早于保留策略的 SecurityAuditLog 记录（默认 MMSTAR_AUDIT_RETENTION_DAYS）。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=None,
            help="覆盖 settings 中的保留天数",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="仅统计将删除条数，不写库",
        )

    def handle(self, *args, **options):
        days = options["days"]
        if days is None:
            days = int(getattr(settings, "MMSTAR_AUDIT_RETENTION_DAYS", 365))
        cutoff = timezone.now() - timedelta(days=max(1, days))
        qs = SecurityAuditLog.objects.filter(CreatedAt__lt=cutoff)
        n = qs.count()
        if options["dry_run"]:
            self.stdout.write(f"[dry-run] would delete {n} rows older than {cutoff.isoformat()}")
            return
        deleted, _ = qs.delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted {deleted} audit rows (cutoff {cutoff.isoformat()})"))
