from utils.basemodel import BaseModel
from django.db import models


# Create your models here.
class UserProfile(BaseModel):
    """user table"""
    username = models.CharField(max_length=11, verbose_name="用户名", unique=True)
    password = models.CharField(max_length=32)
    email = models.EmailField()
    phone = models.CharField(max_length=11)
    is_active = models.BooleanField(default=False, verbose_name="是否激活")

    class Meta:
        # 应用名_类名 非驼峰
        db_table = "user_user_profile"

    def __str__(self):
        return f"{self.id}-{self.username}"

class Address(BaseModel):
    # waijiang [user:address 1:n]
    user_profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    receiver = models.CharField("收件人", max_length=11)
    address = models.CharField("收件地址", max_length=100)
    postcode = models.CharField("邮编", max_length=6)
    receiver_mobile = models.CharField("手机号", max_length=11)
    # tag
    tag = models.CharField("标签", max_length=11)
    is_default = models.BooleanField("是否为默认地址", default=False)
    # weishanchu
    is_active = models.BooleanField("是否删除", default=True)

    class Meta:
        db_table = "user_address"

    def __str__(self):
        return f"{self.id}-{self.address}"


class WeiBoProfile(BaseModel):
    # foreign key weibo_to_user 1:1
    user_profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, null=True)
    wuid = models.CharField(verbose_name="微博uid", max_length=10, db_index=True, unique=True)
    access_token = models.CharField(verbose_name="微博授权令牌", max_length=32)

    class Meta:
        db_table = "user_weibo_profile"