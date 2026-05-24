"""Re-run PaddleOCR and parsing on all uploaded invoice files."""
from django.core.management.base import BaseCommand

from extractor.models import Invoice
from extractor.services import reprocess_invoice


class Command(BaseCommand):
    help = "Re-extract and re-parse all uploaded invoices (PaddleOCR + JSON)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--id",
            type=int,
            action="append",
            dest="ids",
            help="Only reprocess specific invoice ID(s)",
        )

    def handle(self, *args, **options):
        qs = Invoice.objects.all().order_by("id")
        if options["ids"]:
            qs = qs.filter(id__in=options["ids"])

        total = qs.count()
        if total == 0:
            self.stdout.write("No invoices to reprocess.")
            return

        ok = err = 0
        for inv in qs:
            self.stdout.write(f"Processing #{inv.id} {inv.original_filename} ...")
            try:
                parsed = reprocess_invoice(inv)
                conf = parsed.get("confidence", "?")
                items = len(parsed.get("line_items") or [])
                grand = (parsed.get("summary") or {}).get("grand_total")
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  OK — confidence={conf}, items={items}, grand_total={grand}"
                    )
                )
                ok += 1
            except Exception as exc:
                self.stdout.write(self.style.ERROR(f"  FAILED — {exc}"))
                err += 1

        self.stdout.write(f"\nDone: {ok} succeeded, {err} failed, {total} total.")
