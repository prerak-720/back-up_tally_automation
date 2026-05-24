from django.db import models


class Invoice(models.Model):
    file = models.FileField(upload_to="")
    original_filename = models.CharField(max_length=255)
    extraction_method = models.CharField(
        max_length=20,
        choices=[("digital", "Digital"), ("ocr", "OCR")],
        blank=True,
    )
    extracted_text = models.TextField(blank=True)
    extracted_json = models.JSONField(default=dict, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.original_filename
