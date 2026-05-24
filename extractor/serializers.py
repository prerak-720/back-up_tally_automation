from rest_framework import serializers
from .models import Invoice


class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = [
            "id",
            "original_filename",
            "extraction_method",
            "extracted_text",
            "extracted_json",
            "uploaded_at",
        ]
