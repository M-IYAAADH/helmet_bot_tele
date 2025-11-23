# inventory/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ProductViewSet,
    SKUSequenceViewSet,
    BatchViewSet,
    HelmetItemViewSet,
    SaleViewSet,
    AccountViewSet,
    MainTransactionViewSet,
)

router = DefaultRouter()
router.register(r"products", ProductViewSet, basename="product")
router.register(r"sku-sequences", SKUSequenceViewSet, basename="sku-sequence")
router.register(r"batches", BatchViewSet, basename="batch")
router.register(r"items", HelmetItemViewSet, basename="helmet-item")
router.register(r"sales", SaleViewSet, basename="sale")
router.register(r"accounts", AccountViewSet, basename="account")
router.register(r"transactions", MainTransactionViewSet, basename="transaction")

urlpatterns = [
    path("api/", include(router.urls)),
]
