from django.urls import path
from . import views

urlpatterns = [
    path("upload/", views.upload_invoice, name="upload-invoice"),
    path("invoices/", views.list_invoices, name="list-invoices"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice-detail"),
    path("invoices/<int:pk>/parse/", views.parse_invoice, name="parse-invoice"),
    path("invoices/<int:pk>/reextract/", views.reextract_invoice, name="reextract-invoice"),
    path(
        "invoices/reprocess-all/",
        views.reprocess_all_invoices,
        name="reprocess-all-invoices",
    ),
]
