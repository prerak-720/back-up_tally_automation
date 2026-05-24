import os

from pathlib import Path



from django.conf import settings

from rest_framework import status

from rest_framework.decorators import api_view

from rest_framework.response import Response



from .models import Invoice
from .serializers import InvoiceSerializer
from .services import parse_and_store_invoice, reprocess_invoice





@api_view(["POST"])

def upload_invoice(request):

    """Upload a PDF/image invoice, extract text, and parse to JSON."""

    uploaded_file = request.FILES.get("file")

    if not uploaded_file:

        return Response(

            {"error": "No file provided. Send a PDF as 'file'."},

            status=status.HTTP_400_BAD_REQUEST,

        )



    allowed_ext = (".pdf", ".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp")

    if not uploaded_file.name.lower().endswith(allowed_ext):

        return Response(

            {"error": "Supported formats: PDF, JPEG, PNG, BMP, TIFF, WebP"},

            status=status.HTTP_400_BAD_REQUEST,

        )



    invoice = Invoice.objects.create(

        file=uploaded_file,

        original_filename=uploaded_file.name,

    )



    pdf_path = str(invoice.file.path)



    try:
        parsed = reprocess_invoice(invoice)
        result = {
            "method": invoice.extraction_method,
            "pages_text": invoice.extracted_text,
            "ocr_engine": "paddleocr" if invoice.extraction_method == "ocr" else None,
        }
        txt_path = str(settings.EXTRACTED_TEXT_DIR / f"{Path(pdf_path).stem}.txt")



        return Response(

            {

                "id": invoice.id,

                "filename": invoice.original_filename,

                "method": result["method"],

                "extracted_text": result["pages_text"][:2000],

                "extracted_json": parsed,

                "text_saved_to": os.path.basename(txt_path),

                "json_saved_to": Path(invoice.original_filename).stem + ".json",

            },

            status=status.HTTP_201_CREATED,

        )



    except Exception as e:

        invoice.delete()

        return Response(

            {"error": f"Extraction failed: {str(e)}"},

            status=status.HTTP_500_INTERNAL_SERVER_ERROR,

        )





@api_view(["GET"])

def list_invoices(request):

    """List all uploaded invoices."""

    invoices = Invoice.objects.all().order_by("-uploaded_at")

    serializer = InvoiceSerializer(invoices, many=True)

    return Response(serializer.data)





@api_view(["GET"])

def invoice_detail(request, pk):

    """Get full extracted text and JSON for a single invoice."""

    try:

        invoice = Invoice.objects.get(pk=pk)

    except Invoice.DoesNotExist:

        return Response(

            {"error": "Invoice not found."}, status=status.HTTP_404_NOT_FOUND

        )

    serializer = InvoiceSerializer(invoice)

    return Response(serializer.data)





@api_view(["POST"])

def parse_invoice(request, pk):

    """Re-parse extracted text into JSON for an existing invoice."""

    try:

        invoice = Invoice.objects.get(pk=pk)

    except Invoice.DoesNotExist:

        return Response(

            {"error": "Invoice not found."}, status=status.HTTP_404_NOT_FOUND

        )



    if not invoice.extracted_text:

        return Response(

            {"error": "No extracted text. Upload and extract first."},

            status=status.HTTP_400_BAD_REQUEST,

        )



    parsed = parse_and_store_invoice(invoice)

    return Response({"id": invoice.id, "extracted_json": parsed})


@api_view(["POST"])
def reextract_invoice(request, pk):
    """Re-run OCR and parsing from the saved file."""
    try:
        invoice = Invoice.objects.get(pk=pk)
    except Invoice.DoesNotExist:
        return Response(
            {"error": "Invoice not found."}, status=status.HTTP_404_NOT_FOUND
        )

    if not invoice.file:
        return Response(
            {"error": "No file on record."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        reprocess_invoice(invoice)
        serializer = InvoiceSerializer(invoice)
        return Response(serializer.data)
    except Exception as e:
        return Response(
            {"error": f"Re-extraction failed: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["POST"])
def reprocess_all_invoices(request):
    """Re-run PaddleOCR + parsing on every uploaded file."""
    invoices = Invoice.objects.all().order_by("-uploaded_at")
    results = []
    ok = err = 0

    for invoice in invoices:
        try:
            reprocess_invoice(invoice)
            ok += 1
            results.append(
                {
                    "id": invoice.id,
                    "filename": invoice.original_filename,
                    "status": "ok",
                    "confidence": (invoice.extracted_json or {}).get("confidence"),
                }
            )
        except Exception as exc:
            err += 1
            results.append(
                {
                    "id": invoice.id,
                    "filename": invoice.original_filename,
                    "status": "error",
                    "error": str(exc),
                }
            )

    return Response(
        {
            "processed": len(results),
            "succeeded": ok,
            "failed": err,
            "results": results,
        }
    )

