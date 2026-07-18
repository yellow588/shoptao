from django.db import models

from user.models import UserProfile
from utils.basemodel import BaseModel
from goods.models import SKU


STATUS_CHOICES = (
    (1, "待付款"),
    (2, "待发货"),
    (3, "待收货"),
    (4, "订单完成")
)
# Create your models here.
class OrderInfo(BaseModel):
    """order table"""
    user_profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    order_id = models.CharField(max_length=64, primary_key=True, verbose_name="订单编号")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="总金额")
    total_count = models.IntegerField(verbose_name="商品总数")
    pay_method = models.SmallIntegerField(default=1, verbose_name="支付方式")
    freight = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="运费")
    status = models.SmallIntegerField(verbose_name="订单状态", choices=STATUS_CHOICES)

    receiver = models.CharField("收件人", max_length=11)
    address = models.CharField("收件地址", max_length=100)
    receiver_mobile = models.CharField("手机号", max_length=11)
    tag = models.CharField("标签", max_length=11)

    class Meta:
        db_table = "orders_order_info"

    def __str__(self):
        return f"{self.order_id}-{self.status}"


class OrderGoods(BaseModel):
    """order goods table"""
    order_info = models.ForeignKey(OrderInfo, on_delete=models.CASCADE)
    sku = models.ForeignKey(SKU, on_delete=models.CASCADE)

    count = models.IntegerField(default=1, verbose_name="数量")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="单价")

    class Meta:
        db_table = "orders_order_goods"
