from rest_framework import serializers

from .models import Client, Invoice, InvoiceItem


class ClientSerializer(serializers.ModelSerializer):
    company_logo = serializers.ImageField()
    owner = serializers.SerializerMethodField()

    class Meta:
        model = Client
        fields = [
            "id",
            "owner",
            "client_name",
            "company_name",
            "description",
            "email",
            "phone_number",
            "company_logo",
        ]
        read_only_fields = ["owner"]

    def get_owner(self, obj):
        return obj.owner.email if obj.owner else None

    def create(self, validated_data):
        user = self.context["request"].user
        return Client.objects.create(owner=user, **validated_data)


class InvoiceItemSerializer(serializers.ModelSerializer):
    total_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = InvoiceItem
        fields = [
            "id",
            "product_name",
            "product_price",
            "quantity",
            "total_price",
        ]

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than 0.")
        return value

    def validate_product_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Product price must be greater than 0.")
        return value


class InvoiceSerializer(serializers.ModelSerializer):
    invoice_items = InvoiceItemSerializer(many=True)
    invoice_id = serializers.CharField(read_only=True)
    total_amount = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    client = serializers.UUIDField(write_only=True)
    client_name = serializers.SerializerMethodField()
    owner = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_id",
            "owner",
            "client",
            "client_name",
            "project_description",
            "due_date",
            "invoice_items",
            "payment_status",
            "additional_notes",
            "amount_paid",
            "total_amount",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "owner",
            "invoice_id",
            "total_amount",
            "created_at",
            "updated_at",
        ]

    def get_client_name(self, obj):
        return obj.client.client_name if obj.client else None

    def get_owner(self, obj):
        return obj.owner.email if obj.owner else None

    def validate_amount_paid(self, value):
        if value < 0:
            raise serializers.ValidationError("Amount paid cannot be negative.")
        return value

    def validate(self, attrs):
        client_id = attrs.get("client")
        user = self.context["request"].user

        if client_id:
            try:
                client = Client.objects.get(id=client_id)
                if client.owner != user:
                    raise serializers.ValidationError(
                        "You can only create invoices for your own clients."
                    )
                attrs["client_obj"] = client
            except Client.DoesNotExist as exc:
                raise serializers.ValidationError("Client does not exist.") from exc

        payment_status = attrs.get("payment_status")
        amount_paid = attrs.get("amount_paid", 0)

        if payment_status == "paid_in_full" and amount_paid == 0:
            raise serializers.ValidationError(
                "Amount paid is required for 'Paid in Full' status."
            )

        if payment_status == "unpaid" and amount_paid > 0:
            raise serializers.ValidationError(
                "Amount paid should be 0 for 'Unpaid' status."
            )

        if payment_status == "partially_paid" and amount_paid == 0:
            raise serializers.ValidationError(
                "Amount paid is required for 'Partially Paid' status."
            )

        return attrs

    def create(self, validated_data):
        invoice_items_data = validated_data.pop("invoice_items")
        user = self.context["request"].user

        client_obj = validated_data.pop("client_obj")
        validated_data.pop("client", None)

        invoice = Invoice.objects.create(
            owner=user, client=client_obj, **validated_data
        )

        for item_data in invoice_items_data:
            InvoiceItem.objects.create(invoice=invoice, **item_data)

        invoice.calculate_total()

        return invoice

    def update(self, instance, validated_data):
        invoice_items_data = validated_data.pop("invoice_items", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if invoice_items_data is not None:
            instance.invoice_items.all().delete()

            for item_data in invoice_items_data:
                InvoiceItem.objects.create(invoice=instance, **item_data)

        instance.calculate_total()

        return instance


class InvoiceListSerializer(serializers.ModelSerializer):

    client_name = serializers.SerializerMethodField()
    items_count = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_id",
            "client_name",
            "project_description",
            "due_date",
            "payment_status",
            "total_amount",
            "items_count",
            "created_at",
        ]

    def get_client_name(self, obj):
        return obj.client.client_name if obj.client else None

    def get_items_count(self, obj):
        return obj.invoice_items.count()
