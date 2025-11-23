# inventory/views.py
from django.core.exceptions import ValidationError
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from .models import (
    Product,
    SKUSequence,
    Batch,
    HelmetItem,
    Sale,
    Account,
    MainTransaction,
)
from .serializers import (
    ProductSerializer,
    SKUSequenceSerializer,
    BatchSerializer,
    HelmetItemSerializer,
    SaleSerializer,
    CreateSaleRequestSerializer,
    AccountSerializer,
    MainTransactionSerializer,
    ExpenseIncomeSerializer,
)
from .services import create_sale_for_batch, add_expense, add_income


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all().order_by("id")
    serializer_class = ProductSerializer


class SKUSequenceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SKUSequence.objects.all()
    serializer_class = SKUSequenceSerializer


class BatchViewSet(viewsets.ModelViewSet):
    queryset = Batch.objects.all().order_by("-created_at")
    serializer_class = BatchSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["status", "product"]
    ordering_fields = ["created_at", "status"]

    @action(detail=True, methods=["post"])
    def mark_received(self, request, pk=None):
        """
        ORDERED -> RECEIVED + generate SKUs.
        Body: { "size": "M" }
        """
        batch = self.get_object()
        size = request.data.get("size") or batch.product.default_size or "M"
        try:
            items_qs = batch.mark_received_and_generate_skus(size=size)
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        skus = list(items_qs.values_list("sku", flat=True))
        return Response(
            {
                "batch_id": batch.id,
                "order_id": batch.order_id,
                "product": batch.product.prefix,
                "size": size,
                "status": batch.status,
                "count": len(skus),
                "skus": skus,
            }
        )

    @action(detail=True, methods=["post"])
    def move_to_in_stock(self, request, pk=None):
        """
        RECEIVED -> IN_STOCK
        """
        batch = self.get_object()
        try:
            batch.move_to_in_stock()
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "batch_id": batch.id,
                "order_id": batch.order_id,
                "status": batch.status,
            }
        )


class HelmetItemViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HelmetItem.objects.all().order_by("-created_at")
    serializer_class = HelmetItemSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["status", "product", "batch", "size"]
    ordering_fields = ["created_at", "sku"]


class AccountViewSet(viewsets.ModelViewSet):
    queryset = Account.objects.all().order_by("id")
    serializer_class = AccountSerializer

    @action(detail=False, methods=["post"])
    def add_expense(self, request):
        serializer = ExpenseIncomeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = serializer.validated_data["account"]
        amount = serializer.validated_data["amount"]
        note = serializer.validated_data.get("note", "")
        product = serializer.validated_data.get("product")

        try:
            add_expense(amount=amount, account=account, note=note, product=product)
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"status": "ok"})

    @action(detail=False, methods=["post"])
    def add_income(self, request):
        serializer = ExpenseIncomeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = serializer.validated_data["account"]
        amount = serializer.validated_data["amount"]
        note = serializer.validated_data.get("note", "")
        product = serializer.validated_data.get("product")

        try:
            add_income(amount=amount, account=account, note=note, product=product)
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"status": "ok"})


class SaleViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only list of sales. Creation is via /sales/create_sale/ action.
    """
    queryset = Sale.objects.all().order_by("-date")
    serializer_class = SaleSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["product", "batch", "payment_method"]
    ordering_fields = ["date", "sale_price", "profit"]

    @action(detail=False, methods=["post"])
    def create_sale(self, request):
        """
        Body:
        {
          "product_id": 1,
          "batch_id": 10,
          "quantity": 2,
          "sale_price_per_unit": "1125.00",
          "payment_method": "Cash",
          "account_id": 1
        }
        """
        serializer = CreateSaleRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = serializer.validated_data["product"]
        batch = serializer.validated_data["batch"]
        quantity = serializer.validated_data["quantity"]
        sale_price_per_unit = serializer.validated_data["sale_price_per_unit"]
        payment_method = serializer.validated_data["payment_method"]
        account = serializer.validated_data["account"]

        try:
            sales = create_sale_for_batch(
                product=product,
                batch=batch,
                quantity=quantity,
                sale_price_per_unit=sale_price_per_unit,
                payment_method=payment_method,
                account=account,
            )
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(SaleSerializer(sales, many=True).data, status=status.HTTP_201_CREATED)


class MainTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only master list for external reporting site.
    """
    queryset = MainTransaction.objects.all().order_by("-created_at")
    serializer_class = MainTransactionSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["type", "product", "sku", "account", "order_id"]
    ordering_fields = ["created_at", "sale_price", "profit", "cost"]
