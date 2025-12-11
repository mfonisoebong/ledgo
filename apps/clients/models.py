from django.contrib.auth import get_user_model
from django.db import models
from django.utils.translation import gettext_lazy as _
from phonenumber_field.modelfields import PhoneNumberField

from apps.common.models import BaseModel

User = get_user_model()


# Create your models here.
class Client(BaseModel):
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="clients",
        verbose_name=_("Owner"),
    )
    client_name = models.CharField(max_length=255, verbose_name=_("Client Name"))
    company_name = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Company Name")
    )
    description = models.TextField(null=True, blank=True, verbose_name=_("Description"))
    email = models.EmailField(
        max_length=255, unique=True, verbose_name=_("Email Address")
    )
    phone_number = PhoneNumberField(verbose_name=_("Phone Number"))
    company_logo = models.ImageField(
        upload_to="client_logos/",
        null=True,
        blank=True,
        verbose_name=_("Company Logo"),
    )

    def __str__(self):
        return f"{self.client_name}"


class Invoice(BaseModel):
    class PaymentStatus(models.TextChoices):
        FULL = "paid_in_full", _("Paid in Full")
        UNPAID = "unpaid", _("Unpaid")
        PARTIAL = "partially_paid", _("Partially Paid")

    invoice_id = models.CharField(
        max_length=20, unique=True, editable=False, verbose_name=_("Invoice ID")
    )

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="invoices",
        verbose_name=_("Owner"),
    )

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="invoices",
        verbose_name=_("Client"),
    )

    project_description = models.TextField(verbose_name=_("Project Description"))

    due_date = models.DateField(verbose_name=_("Due Date"))

    additional_notes = models.TextField(
        blank=True, null=True, verbose_name=_("Additional Notes")
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        verbose_name=_("Payment Status"),
    )

    amount_paid = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name=_("Amount Paid"),
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name=_("Total Amount"),
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Invoice")
        verbose_name_plural = _("Invoices")

    def __str__(self):
        return f"{self.invoice_id} - {self.client.client_name}"

    def save(self, *args, **kwargs):
        if not self.invoice_id:
            from django.db import transaction

            with transaction.atomic():
                last_invoice = (
                    Invoice.objects.select_for_update().order_by("pkid").last()
                )
                if last_invoice and last_invoice.invoice_id:
                    try:
                        invoice_int = int(last_invoice.invoice_id.split("-")[1])
                        invoice_int += 1
                        self.invoice_id = f"INV-{invoice_int:06d}"
                    except (ValueError, IndexError):
                        # If parsing fails, start from 1
                        self.invoice_id = "INV-000001"
                else:
                    self.invoice_id = "INV-000001"

        super().save(*args, **kwargs)

    def calculate_total(self):
        total = sum(item.total_price for item in self.invoice_items.all())
        self.total_amount = total
        self.save(update_fields=["total_amount"])
        return total


class InvoiceItem(BaseModel):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="invoice_items",
        verbose_name=_("Invoice"),
    )

    product_name = models.CharField(max_length=255, verbose_name=_("Product Name"))

    product_price = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name=_("Product Price")
    )

    quantity = models.PositiveIntegerField(default=1, verbose_name=_("Quantity"))

    total_price = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name=_("Total Price")
    )

    class Meta:
        verbose_name = _("Invoice Item")
        verbose_name_plural = _("Invoice Items")

    def __str__(self):
        return f"{self.product_name} - {self.invoice.invoice_id}"

    def save(self, *args, **kwargs):
        self.total_price = self.product_price * self.quantity
        super().save(*args, **kwargs)

        self.invoice.calculate_total()
