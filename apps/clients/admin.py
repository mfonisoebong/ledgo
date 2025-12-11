from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Client, Invoice, InvoiceItem


@admin.register(Client)
class ClientAdmin(ModelAdmin):
    list_display = [
        "client_name",
        "company_name",
        "email",
        "phone_number",
        "owner",
        "created_at",
    ]
    list_filter = ["created_at", "owner"]
    search_fields = ["client_name", "company_name", "email", "owner__email"]


@admin.register(Invoice)
class InvoiceAdmin(ModelAdmin):
    list_display = [
        "invoice_id",
        "created_at",
        "owner",
        "due_date",
        "total_amount",
        "payment_status",
    ]
    list_filter = ["payment_status", "created_at", "due_date"]
    search_fields = ["invoice_id", "owner__email", "client__client_name"]
    readonly_fields = ["invoice_id", "total_amount", "created_at", "updated_at"]

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False


@admin.register(InvoiceItem)
class InvoiceItemAdmin(ModelAdmin):
    list_display = [
        "product_name",
        "invoice",
        "product_price",
        "quantity",
        "total_price",
    ]
    readonly_fields = ["total_price"]

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False
