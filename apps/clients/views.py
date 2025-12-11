from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.common.utils import response

from .models import Client, Invoice
from .serializers import ClientSerializer, InvoiceListSerializer, InvoiceSerializer


# Create your views here.
class ClientViewSet(viewsets.GenericViewSet):
    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get_queryset(self):
        return self.queryset.filter(owner=self.request.user)

    @action(detail=False, methods=["post"])
    def create_client(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            client = serializer.save()
            return response(
                status="success",
                message="Client created successfully",
                data=serializer.data,
                errors=None,
                status_code=status.HTTP_201_CREATED,
            )
        return response(
            status="error",
            message="Client creation failed",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(detail=False, methods=["get"])
    def get_all_clients(self, request):
        clients = self.get_queryset()
        serializer = self.get_serializer(clients, many=True)
        return response(
            status="success",
            message="Clients retrieved successfully",
            data={"clients": serializer.data, "total": clients.count()},
            errors=None,
            status_code=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["get"])
    def get_client(self, request, id=None):
        try:
            client = self.get_object()
            serializer = self.get_serializer(client)
            return response(
                status="success",
                message="Client retrieved successfully",
                data=serializer.data,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        except Client.DoesNotExist:
            return response(
                status="error",
                message="Client not found",
                data=None,
                errors={"detail": "Client does not exist."},
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @action(detail=True, methods=["patch"])
    def update_client(self, request, id=None):
        try:
            client = self.get_object()
            serializer = self.get_serializer(client, data=request.data, partial=True)
            if serializer.is_valid():
                updated_client = serializer.save()
                return response(
                    status="success",
                    message="Client updated successfully",
                    data=serializer.data,
                    errors=None,
                    status_code=status.HTTP_200_OK,
                )
            return response(
                status="error",
                message="Client update failed",
                data=None,
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Client.DoesNotExist:
            return response(
                status="error",
                message="Client not found",
                data=None,
                errors={"detail": "Client does not exist."},
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @action(detail=True, methods=["delete"])
    def delete_client(self, request, id=None):
        try:
            client = self.get_object()
            client.delete()
            return response(
                status="success",
                message="Client deleted successfully",
                data=None,
                errors=None,
                status_code=status.HTTP_204_NO_CONTENT,
            )
        except Client.DoesNotExist:
            return response(
                status="error",
                message="Client not found",
                data=None,
                errors={"detail": "Client does not exist."},
                status_code=status.HTTP_404_NOT_FOUND,
            )


class InvoiceViewSet(viewsets.GenericViewSet):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get_queryset(self):
        return self.queryset.filter(owner=self.request.user)

    def get_serializer_class(self):
        if self.action == "get_all_invoices":
            return InvoiceListSerializer
        return InvoiceSerializer

    @action(detail=False, methods=["post"])
    def create_invoice(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            invoice = serializer.save()
            return response(
                status="success",
                message="Invoice created successfully",
                data=serializer.data,
                errors=None,
                status_code=status.HTTP_201_CREATED,
            )
        return response(
            status="error",
            message="Invoice creation failed",
            data=None,
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @action(detail=False, methods=["get"])
    def get_all_invoices(self, request):
        invoices = self.get_queryset().order_by("-created_at")

        payment_status_filter = request.query_params.get("payment_status", None)
        if payment_status_filter:
            if payment_status_filter.lower() == "paid":
                invoices = invoices.filter(payment_status="paid_in_full")
            elif payment_status_filter.lower() == "unpaid":
                invoices = invoices.filter(payment_status="unpaid")
            elif payment_status_filter.lower() == "overdue":
                today = timezone.now().date()
                invoices = invoices.filter(
                    payment_status__in=["unpaid", "partially_paid"], due_date__lt=today
                )

        serializer = self.get_serializer(invoices, many=True)
        return response(
            status="success",
            message="Invoices retrieved successfully",
            data={"invoices": serializer.data, "total": invoices.count()},
            errors=None,
            status_code=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["get"])
    def get_invoice(self, request, id=None):
        try:
            invoice = self.get_object()
            serializer = self.get_serializer(invoice)
            return response(
                status="success",
                message="Invoice retrieved successfully",
                data=serializer.data,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        except Invoice.DoesNotExist:
            return response(
                status="error",
                message="Invoice not found",
                data=None,
                errors={"detail": "Invoice does not exist."},
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @action(detail=True, methods=["patch"])
    def update_invoice(self, request, id=None):
        try:
            invoice = self.get_object()
            serializer = self.get_serializer(invoice, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return response(
                    status="success",
                    message="Invoice updated successfully",
                    data=serializer.data,
                    errors=None,
                    status_code=status.HTTP_200_OK,
                )
            return response(
                status="error",
                message="Invoice update failed",
                data=None,
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        except Invoice.DoesNotExist:
            return response(
                status="error",
                message="Invoice not found",
                data=None,
                errors={"detail": "Invoice does not exist."},
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @action(detail=True, methods=["delete"])
    def delete_invoice(self, request, id=None):
        try:
            invoice = self.get_object()
            invoice.delete()
            return response(
                status="success",
                message="Invoice deleted successfully",
                data=None,
                errors=None,
                status_code=status.HTTP_204_NO_CONTENT,
            )
        except Invoice.DoesNotExist:
            return response(
                status="error",
                message="Invoice not found",
                data=None,
                errors={"detail": "Invoice does not exist."},
                status_code=status.HTTP_404_NOT_FOUND,
            )

    @action(detail=True, methods=["patch"])
    def update_payment_status(self, request, id=None):
        try:
            invoice = self.get_object()
            payment_status = request.data.get("payment_status")
            amount_paid = request.data.get("amount_paid")

            if not payment_status:
                return response(
                    status="error",
                    message="Payment status is required",
                    data=None,
                    errors={"payment_status": ["This field is required."]},
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            invoice.payment_status = payment_status
            if amount_paid is not None:
                invoice.amount_paid = amount_paid

            if payment_status == "paid_in_full" and invoice.amount_paid == 0:
                return response(
                    status="error",
                    message="Amount paid is required for 'Paid in Full' status",
                    data=None,
                    errors={
                        "amount_paid": [
                            "This field is required for paid in full status."
                        ]
                    },
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            if payment_status == "unpaid" and invoice.amount_paid > 0:
                invoice.amount_paid = 0

            if payment_status == "partially_paid" and invoice.amount_paid == 0:
                return response(
                    status="error",
                    message="Amount paid is required for 'Partially Paid' status",
                    data=None,
                    errors={
                        "amount_paid": [
                            "This field is required for partially paid status."
                        ]
                    },
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            invoice.save()
            serializer = self.get_serializer(invoice)

            return response(
                status="success",
                message="Payment status updated successfully",
                data=serializer.data,
                errors=None,
                status_code=status.HTTP_200_OK,
            )
        except Invoice.DoesNotExist:
            return response(
                status="error",
                message="Invoice not found",
                data=None,
                errors={"detail": "Invoice does not exist."},
                status_code=status.HTTP_404_NOT_FOUND,
            )
