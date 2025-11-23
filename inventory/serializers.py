# inventory/serializers.py
from rest_framework import serializers

from .models import (
    Product,
    SKUSequence,
    Batch,
    HelmetItem,
    Sale,
    Account,
    MainTransaction,
)


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "product_id", "name", "prefix", "default_size"]


class SKUSequenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = SKUSequence
        fields = ["id", "group", "last_serial"]


class BatchSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(), source="product", write_only=True
    )

    class Meta:
        model = Batch
        fields = [
            "id",
            "order_id",
            "product",
            "product_id",
            "quantity",
            "unit_price",
            "status",
            "delivery_name",
            "created_at",
            "received_at",
            "in_stock_at",
        ]


class HelmetItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = HelmetItem
        fields = [
            "id",
            "sku",
            "product",
            "serial_number",
            "size",
            "batch",
            "unit_cost",
            "status",
            "created_at",
        ]


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["id", "name", "balance", "created_at"]


class SaleSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = Sale
        fields = [
            "id",
            "sku",
            "product",
            "batch",
            "cost",
            "sale_price",
            "profit",
            "date",
            "payment_method",
            "created_at",
        ]


class CreateSaleRequestSerializer(serializers.Serializer):
    """
    For POST /api/sales/create_sale/
    """
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(), source="product"
    )
    batch_id = serializers.PrimaryKeyRelatedField(
        queryset=Batch.objects.all(), source="batch"
    )
    quantity = serializers.IntegerField(min_value=1)
    sale_price_per_unit = serializers.DecimalField(max_digits=12, decimal_places=2)
    payment_method = serializers.CharField(max_length=50)
    account_id = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.all(), source="account"
    )

    def validate(self, data):
        batch = data["batch"]
        product = data["product"]
        if batch.product_id != product.id:
            raise serializers.ValidationError("Batch does not belong to this product.")
        return data


class MainTransactionSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    account = AccountSerializer(read_only=True)

    class Meta:
        model = MainTransaction
        fields = [
            "id",
            "type",
            "product",
            "sku",
            "order_id",
            "qty_in",
            "qty_out",
            "cost",
            "sale_price",
            "profit",
            "account",
            "created_at",
            "note",
        ]


class ExpenseIncomeSerializer(serializers.Serializer):
    account_id = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.all(), source="account"
    )
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    note = serializers.CharField(allow_blank=True, required=False)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
        source="product",
        required=False,
        allow_null=True,
    )
