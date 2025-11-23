# inventory/models.py
from django.db import models, transaction
from django.db.models import F
from django.utils import timezone
from django.core.exceptions import ValidationError


BATCH_STATUS = [
    ("ORDERED", "Ordered"),
    ("RECEIVED", "Received"),
    ("IN_STOCK", "In Stock"),
    ("SOLD", "Sold"),
]

ITEM_STATUS = [
    ("RECEIVED", "Received"),
    ("IN_STOCK", "In Stock"),
    ("SOLD", "Sold"),
]

TRANSACTION_TYPES = [
    ("STOCK_IN", "Stock In"),
    ("SALE", "Sale"),
    ("EXPENSE", "Expense"),
    ("INCOME", "Income"),
]


class Product(models.Model):
    product_id = models.CharField(max_length=20, unique=True)  # e.g. P001
    name = models.CharField(max_length=80)                     # e.g. Matte Black
    prefix = models.CharField(max_length=20)                   # e.g. BLK-MT
    default_size = models.CharField(max_length=5, default="M")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.prefix})"


class SKUSequence(models.Model):
    """
    Tracks last serial per group (PREFIX-SIZE, e.g. BLK-MT-M).
    """
    group = models.CharField(max_length=40, unique=True)
    last_serial = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.group}: {self.last_serial}"


class Batch(models.Model):
    """
    Batch of helmets from Temu etc.
    Status workflow: ORDERED -> RECEIVED -> IN_STOCK -> SOLD
    """
    order_id = models.CharField(max_length=100, blank=True, null=True)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="batches")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=BATCH_STATUS, default="ORDERED")
    delivery_name = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    received_at = models.DateTimeField(blank=True, null=True)
    in_stock_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"Batch {self.id} | {self.product.prefix} | {self.quantity} | {self.status}"

    def clean(self):
        if self.quantity <= 0:
            raise ValidationError("Quantity must be > 0")

    @transaction.atomic
    def mark_received_and_generate_skus(self, size: str):
        """
        ORDERED -> RECEIVED
        - lock SKUSequence row for this prefix+size
        - generate HelmetItem rows with SKUs
        - create STOCK_IN MainTransaction rows
        """
        if self.status != "ORDERED":
            raise ValidationError("Only ORDERED batches can be marked RECEIVED")

        group = f"{self.product.prefix}-{size}"

        # Ensure SKUSequence exists, then lock row to avoid race conditions
        seq, created = SKUSequence.objects.get_or_create(group=group, defaults={"last_serial": 0})
        if not created:
            seq = SKUSequence.objects.select_for_update().get(pk=seq.pk)
        else:
            # newly created row; lock it as well
            seq = SKUSequence.objects.select_for_update().get(pk=seq.pk)

        start_serial = seq.last_serial + 1

        items = []
        transactions = []
        for i in range(self.quantity):
            serial_number = start_serial + i
            serial_str = f"{serial_number:03d}"
            sku = f"{self.product.prefix}-{size}-{serial_str}"

            item = HelmetItem(
                sku=sku,
                product=self.product,
                serial_number=serial_number,
                size=size,
                batch=self,
                unit_cost=self.unit_price,
                status="RECEIVED",
            )
            items.append(item)

            transactions.append(
                MainTransaction(
                    type="STOCK_IN",
                    product=self.product,
                    sku=sku,
                    order_id=self.order_id,
                    qty_in=1,
                    qty_out=0,
                    cost=self.unit_price,
                    sale_price=None,
                    profit=None,
                    account=None,
                    note=f"Received batch {self.id}",
                )
            )

        HelmetItem.objects.bulk_create(items)
        MainTransaction.objects.bulk_create(transactions)

        # bump sequence safely now that we know how many we used
        seq.last_serial = seq.last_serial + self.quantity
        seq.save(update_fields=["last_serial"])

        self.status = "RECEIVED"
        self.received_at = timezone.now()
        self.save(update_fields=["status", "received_at"])

        return HelmetItem.objects.filter(batch=self)

    @transaction.atomic
    def move_to_in_stock(self):
        if self.status != "RECEIVED":
            raise ValidationError("Only RECEIVED batches can be moved to IN_STOCK")

        self.status = "IN_STOCK"
        self.in_stock_at = timezone.now()
        self.save(update_fields=["status", "in_stock_at"])

        HelmetItem.objects.filter(batch=self).update(status="IN_STOCK")


class HelmetItem(models.Model):
    """
    A physical helmet unit identified by SKU.
    """
    sku = models.CharField(max_length=80, unique=True)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="items")
    serial_number = models.PositiveIntegerField()
    size = models.CharField(max_length=5, default="M")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="items")
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=ITEM_STATUS, default="RECEIVED")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.sku


class Account(models.Model):
    """
    Cash, Bank, etc.
    """
    name = models.CharField(max_length=100, unique=True)
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def adjust(self, amount):
        """
        amount > 0 to add, < 0 to subtract.
        """
        self.balance = F("balance") + amount
        self.save(update_fields=["balance"])
        self.refresh_from_db()
        return self.balance

    def __str__(self):
        return f"{self.name} ({self.balance})"


class MainTransaction(models.Model):
    """
    Master list of all movements for reporting site.
    """
    type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    sku = models.CharField(max_length=80, blank=True, null=True)
    order_id = models.CharField(max_length=100, blank=True, null=True)
    qty_in = models.IntegerField(default=0)
    qty_out = models.IntegerField(default=0)
    cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    profit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    account = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    note = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.type} #{self.id}"


class Sale(models.Model):
    """
    One sold unit (1 helmet, 1 SKU).
    """
    sku = models.CharField(max_length=80)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2)
    profit = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)
    payment_method = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sku} - {self.sale_price}"
