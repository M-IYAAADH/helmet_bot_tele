# inventory/admin.py
from django.contrib import admin
from .models import (
    Product,
    SKUSequence,
    Batch,
    HelmetItem,
    Account,
    MainTransaction,
    Sale,
)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("product_id", "name", "prefix", "default_size", "created_at")
    search_fields = ("product_id", "name", "prefix")


@admin.register(SKUSequence)
class SKUSequenceAdmin(admin.ModelAdmin):
    list_display = ("group", "last_serial")
    search_fields = ("group",)


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ("id", "order_id", "product", "quantity", "unit_price", "status", "created_at")
    list_filter = ("status", "product")
    search_fields = ("order_id",)


@admin.register(HelmetItem)
class HelmetItemAdmin(admin.ModelAdmin):
    list_display = ("sku", "product", "size", "batch", "unit_cost", "status", "created_at")
    list_filter = ("status", "product", "size")
    search_fields = ("sku",)


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("name", "balance", "created_at")
    search_fields = ("name",)


@admin.register(MainTransaction)
class MainTransactionAdmin(admin.ModelAdmin):
    list_display = (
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
    )
    list_filter = ("type", "product", "account")
    search_fields = ("sku", "order_id")


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("sku", "product", "batch", "sale_price", "profit", "payment_method", "date")
    list_filter = ("product", "payment_method")
    search_fields = ("sku",)
