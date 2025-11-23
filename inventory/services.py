# inventory/services.py
from decimal import Decimal
from typing import Optional

from django.db import transaction
from django.core.exceptions import ValidationError

from .models import HelmetItem, Sale, MainTransaction, Account, Product, Batch


@transaction.atomic
def create_sale_for_batch(
    *,
    product: Product,
    batch: Batch,
    quantity: int,
    sale_price_per_unit: Decimal,
    payment_method: str,
    account: Account,
):
    """
    Sell `quantity` units from a batch.
    - Locks IN_STOCK items (FIFO)
    - Creates Sale rows (1 per SKU)
    - Marks items SOLD
    - Creates SALE MainTransaction rows
    - Adjusts account balance
    """
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    available_qs = (
        HelmetItem.objects
        .select_for_update()
        .filter(batch=batch, product=product, status="IN_STOCK")
        .order_by("id")
    )

    items = list(available_qs[:quantity])
    if len(items) < quantity:
        raise ValidationError("Not enough stock available for this batch.")

    sales_created = []

    for item in items:
        cost = item.unit_cost
        sale_price = sale_price_per_unit
        profit = sale_price - cost

        sale = Sale.objects.create(
            sku=item.sku,
            product=product,
            batch=batch,
            cost=cost,
            sale_price=sale_price,
            profit=profit,
            payment_method=payment_method,
        )

        item.status = "SOLD"
        item.save(update_fields=["status"])

        MainTransaction.objects.create(
            type="SALE",
            product=product,
            sku=item.sku,
            order_id=batch.order_id,
            qty_in=0,
            qty_out=1,
            cost=cost,
            sale_price=sale_price,
            profit=profit,
            account=account,
            note=f"Sale {sale.id}",
        )

        sales_created.append(sale)

    total_sale_value = sale_price_per_unit * Decimal(quantity)
    account.adjust(total_sale_value)

    return sales_created


@transaction.atomic
def add_expense(
    *,
    amount: Decimal,
    account: Account,
    note: str = "",
    product: Optional[Product] = None,
):
    """
    Add EXPENSE and reduce account balance.
    """
    if amount <= 0:
        raise ValidationError("Amount must be > 0")

    account.adjust(-amount)

    MainTransaction.objects.create(
        type="EXPENSE",
        product=product,
        sku=None,
        order_id=None,
        qty_in=0,
        qty_out=0,
        cost=amount,
        sale_price=None,
        profit=None,
        account=account,
        note=note or "Expense",
    )


@transaction.atomic
def add_income(
    *,
    amount: Decimal,
    account: Account,
    note: str = "",
    product: Optional[Product] = None,
):
    """
    Add INCOME and increase account balance.
    """
    if amount <= 0:
        raise ValidationError("Amount must be > 0")

    account.adjust(amount)

    MainTransaction.objects.create(
        type="INCOME",
        product=product,
        sku=None,
        order_id=None,
        qty_in=0,
        qty_out=0,
        cost=None,
        sale_price=amount,
        profit=None,
        account=account,
        note=note or "Income",
    )
