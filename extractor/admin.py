from django.contrib import admin
from .models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["id", "original_filename", "extraction_method", "uploaded_at"]
    list_filter = ["extraction_method"]
    search_fields = ["original_filename"]
