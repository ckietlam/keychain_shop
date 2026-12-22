"""Order aggregates with immutable checkout snapshots."""

from django.db import models
from django.utils import timezone

from apps.accounts.models import User, new_id
from apps.catalog.models import Product, ProductVariant


class Order(models.Model):
    id = models.CharField(max_length=191, primary_key=True, default=new_id)
    order_code = models.CharField(max_length=191, unique=True, db_column="orderCode")
    user = models.ForeignKey(
        User, models.SET_NULL, related_name="orders", null=True, db_column="userId"
    )
    name = models.CharField(max_length=191)
    lastname = models.CharField(max_length=191)
    full_name = models.CharField(max_length=191, null=True, db_column="fullName")
    phone = models.CharField(max_length=191, db_index=True)
    email = models.CharField(max_length=191, db_index=True)
    province = models.CharField(max_length=191, null=True)
    district = models.CharField(max_length=191, null=True)
    ward = models.CharField(max_length=191, null=True)
    address_detail = models.CharField(
        max_length=191, null=True, db_column="addressDetail"
    )
    company = models.CharField(max_length=191, default="")
    adress = models.CharField(max_length=191, default="")
    apartment = models.CharField(max_length=191, default="")
    postal_code = models.CharField(max_length=191, default="", db_column="postalCode")
    city = models.CharField(max_length=191, default="")
    country = models.CharField(max_length=191, default="Vietnam")
    subtotal = models.IntegerField(default=0)
    shipping_fee = models.IntegerField(default=0, db_column="shippingFee")
    total = models.IntegerField()
    payment_method = models.CharField(
        max_length=191, default="UNVERIFIED", db_column="paymentMethod"
    )
    payment_status = models.CharField(
        max_length=191, default="UNVERIFIED", db_index=True, db_column="paymentStatus"
    )
    status = models.CharField(max_length=191, default="PENDING", db_index=True)
    order_notice = models.TextField(null=True, db_column="orderNotice")
    internal_notes = models.TextField(null=True, db_column="internalNotes")
    date_time = models.DateTimeField(
        null=True, default=timezone.now, db_column="dateTime"
    )
    created_at = models.DateTimeField(
        default=timezone.now, db_index=True, db_column="createdAt"
    )
    updated_at = models.DateTimeField(auto_now=True, db_column="updatedAt")
    history = models.JSONField(default=list)

    class Meta:
        db_table = "Customer_order"


class OrderItem(models.Model):
    id = models.CharField(max_length=191, primary_key=True, default=new_id)
    customer_order = models.ForeignKey(
        Order, models.CASCADE, related_name="products", db_column="customerOrderId"
    )
    product = models.ForeignKey(
        Product, models.PROTECT, related_name="order_items", db_column="productId"
    )
    variant = models.ForeignKey(
        ProductVariant,
        models.SET_NULL,
        related_name="order_items",
        null=True,
        db_column="variantId",
    )
    quantity = models.IntegerField()
    unit_price = models.IntegerField(default=0, db_column="unitPrice")
    product_title = models.CharField(
        max_length=191, default="", db_column="productTitle"
    )
    size_label = models.CharField(max_length=191, null=True, db_column="sizeLabel")
    sku = models.CharField(max_length=191, null=True)
    color = models.CharField(max_length=191, null=True)
    material = models.CharField(max_length=191, null=True)
    is_estimated_snapshot = models.BooleanField(
        default=False, db_column="isEstimatedSnapshot"
    )
    snapshot_source = models.CharField(
        max_length=191, default="CHECKOUT", db_column="snapshotSource"
    )
    custom_text = models.CharField(max_length=255, null=True, db_column="customText")
    custom_font = models.CharField(max_length=100, null=True, db_column="customFont")
    custom_color = models.CharField(max_length=50, null=True, db_column="customColor")
    clasp_type = models.CharField(max_length=50, null=True, db_column="claspType")
    custom_qr_url = models.TextField(null=True, db_column="customQrUrl")
    custom_image_url = models.TextField(null=True, db_column="customImageUrl")
    customization_fee = models.IntegerField(default=0, db_column="customizationFee")

    class Meta:
        db_table = "customer_order_product"


class Payment(models.Model):
    id = models.CharField(max_length=191, primary_key=True, default=new_id)
    order = models.ForeignKey(
        Order, models.PROTECT, related_name="payments", db_column="orderId"
    )
    provider = models.CharField(max_length=191)
    txn_ref = models.CharField(max_length=191, unique=True, db_column="txnRef")
    amount = models.IntegerField()
    status = models.CharField(max_length=191, default="PENDING", db_index=True)
    bank_code = models.CharField(max_length=191, null=True, db_column="bankCode")
    raw_response = models.JSONField(null=True, db_column="rawResponse")
    created_at = models.DateTimeField(
        default=timezone.now, db_index=True, db_column="createdAt"
    )
    updated_at = models.DateTimeField(auto_now=True, db_column="updatedAt")

    class Meta:
        db_table = "Payment"
