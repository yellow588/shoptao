from django.db import transaction
from django.http import JsonResponse
from django.conf import settings
import time

from .models import OrderInfo, OrderGoods
from utils.baseview import BaseView
from user.models import Address
from carts.views import CartsView
from goods.models import SKU, SPUSaleAttr
from alipay import AliPay


with open(f"{settings.BASE_ALIPAY_KEY}/app_private_key.pem", 'r') as f:
    app_private_key_string = f.read()

with open(f"{settings.BASE_ALIPAY_KEY}/alipay_public_key.pem", 'r') as f:
    alipay_public_key_string = f.read()


class MyAlipay(BaseView):
    """
    写一个基类，主要用来初始化alipay对象
    其他视图类继承此类后可以调用类中的任何对象及方法
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.alipay = AliPay(
            appid=settings.ALIPAY_APP_ID,
            app_notify_url=None,
            app_private_key_string=app_private_key_string,
            alipay_public_key_string=alipay_public_key_string,
            sign_type="RSA2",
            # 默认False[生产环境]，设置为True[沙箱环境]
            debug=True

        )


# Create your views here.
class AdvanceView(BaseView):
    def get(self, request, username):
        """
        确认订单页视图逻辑
        """
        # 1. first list: address [{},{},..]
        user = request.myuser
        addresses = self.get_addresses(user.id)
        # 2. second list: sku_list [{},{},..]
        typ = request.GET.get("settlement_type")
        if typ == "0":
            skus_list = self.get_carts_skus_list(user.id)
            skus_list = [sku for sku in skus_list if sku["selected"] == 1]
            result = {
                "code": 200,
                "data": {
                    "addresses": addresses,
                    "sku_list": skus_list
                },
                "base_url": settings.PIC_URL
            }
            return JsonResponse(result)
        else:
            sku_id = request.GET.get("sku_id")
            buy_num = request.GET.get("buy_num")
            if not all([sku_id, buy_num]):
                return JsonResponse({"code":10500, "error":"parameter error"})
            skus_list = self.get_sku_list(sku_id, buy_num)
            result = {
                "code": 200,
                "data": {
                    "addresses": addresses,
                    "sku_list": skus_list,
                    "buy_count": buy_num,
                    "sku_id": sku_id,
                },
                "base_url": settings.PIC_URL
            }

            return JsonResponse(result)

    def get_addresses(self, user_id):
        """
        get someuser's addresses
        :return [{},{}]
        default address as first element
        """
        all_address = Address.objects.filter(user_profile_id=user_id, is_active=True)
        addresses = []
        for add in all_address:
            add_dict = {
                "id": add.id,
                "name": add.receiver,
                "mobile": add.receiver_mobile,
                "title": add.tag,
                "address": add.address
            }
            if add.is_default:
                addresses.insert(0, add_dict)
            else:
                addresses.append(add_dict)
        return addresses

    def get_carts_skus_list(self, user_id):
        cache_key = CartsView().get_cache_key(user_id)
        carts_data = CartsView().get_carts_all_data(cache_key)
        return CartsView().get_skus_list(carts_data)

    def get_sku_list(self, sku_id, buy_num):
        """
        function
        :param sku_id: goods id
        :param buy_num: buy num
        :return: sku_list[{8}]
        """
        try:
            sku = SKU.objects.get(id=sku_id, is_launched=True)
        except Exception as e:
            return {"code": 10501, "error": "this product down"}

        value_query = sku.sale_attr_value.all()
        sku_list = [
            {
                "id": sku.id,
                "name": sku.name,
                "count": int(buy_num),
                "selected": 1,
                "default_image_url": str(sku.default_image_url),
                "price": sku.price,
                "sku_sale_attr_name": [i.spu_sale_attr.name for i in value_query],
                "sku_sale_attr_val": [i.name for i in value_query]
            }
        ]
        return sku_list


class OrderInfoView(MyAlipay):
    def get(self, request, username):
        ty = request.GET.get("type")
        user = request.myuser
        orders_list = self.get_order_data(user, ty)
        result = {
            "code": 200,
            "data": {"orders_list": orders_list},
            "base_url": settings.PIC_URL
        }

        return JsonResponse(result)

    def put(self, request, username):
        order_id = self.request.data.get("order_id")
        try:
            order_info = OrderInfo.objects.get(order_id=order_id)
        except Exception as e:
            return JsonResponse({"code": 10500, "error": "this order info down"})
        order_info.status = 4
        order_info.save()
        return JsonResponse({"code": 200})

    def post(self, request, username):
        """
        generate order info
        1. get data from request body[address_id]
        2. insert data into order table[OrderInfo]
        3. update stock and sales [SKU]
        4. insert data into order goods table[OrderGoods]
        5. return response
        """
        data = request.data
        user = request.myuser
        address_id = data.get("address_id")
        # 1 from index; 0 from cart
        settlement_type = data.get("settlement_type")
        sku_id = data.get("sku_id")
        buy_count = int(data.get("buy_count", 0))
        # time + userid
        order_id = time.strftime("%Y%m%d%H%M%S") + str(user.id)

        total_amount = 0
        total_count = 0
        # address
        try:
            add = Address.objects.get(id=address_id, user_profile=user, is_active=True)
        except Exception as e:
            return JsonResponse({"code": 10504, "error": "error address"})
        # open transaction
        with transaction.atomic():
            sid = transaction.savepoint()
            # 1.insert data into order table[OrderInfo]
            order = OrderInfo.objects.create(
                user_profile = user,
                order_id = order_id,
                total_amount = total_amount,
                total_count = total_count,
                pay_method = 1,
                freight = 1,
                status = 1,
                receiver = add.receiver,
                address = add.address,
                receiver_mobile = add.receiver_mobile,
                tag = add.tag,
            )
            # 2.update stock and sales [SKU]
            if settlement_type == "0":
                carts_dict = self.get_carts_dict(user.id)
                skus = SKU.objects.filter(id__in=carts_dict.keys())
                for sku in skus:
                    while True:
                        # insert into OrderGoods table
                        count = carts_dict[str(sku.id)][0]
                        if count > sku.stock:
                            # rollback
                            transaction.savepoint_rollback(sid)
                            return JsonResponse({"code":10505, "error":"stock not enough"})

                        # 如果是热门商品的库存加减，考虑多并发.乐观锁
                        old_version = sku.version
                        r = SKU.objects.filter(id=sku.id, version=old_version).update(
                            stock=sku.stock - count,
                            sales=sku.sales + count
                        )
                        if r == 0:
                            continue
                        else:
                            break

                    # insert data to OrderGoods
                    OrderGoods.objects.create(
                        order_info_id=order_id,
                        sku_id=sku.id,
                        price=sku.price,
                        count=count
                    )
                    total_amount += sku.price * count
                    total_count += count
                # 清除购物车中已转化为有效订单的商品数据
                carts_count = CartsView().del_carts_dict(user.id)
            else:
                try:
                    sku = SKU.objects.get(id=sku_id, is_launched=True)
                except Exception as e:
                    transaction.savepoint_rollback(sid)
                    return JsonResponse({"code": 10501, "error": "this product down"})

                while True:
                    # insert into OrderGoods table
                    if buy_count > sku.stock:
                        # rollback
                        transaction.savepoint_rollback(sid)
                        return JsonResponse({"code": 10505, "error": "stock not enough"})

                    # 如果是热门商品的库存加减，考虑多并发.乐观锁
                    old_version = sku.version
                    r = SKU.objects.filter(id=sku.id, version=old_version).update(
                        stock=sku.stock - buy_count,
                        sales=sku.sales + buy_count
                    )
                    if r == 0:
                        continue
                    else:
                        break

                # insert data to OrderGoods
                OrderGoods.objects.create(
                    order_info_id=order_id,
                    sku_id=sku.id,
                    price=sku.price,
                    count=buy_count
                )
                total_amount += sku.price * buy_count
                total_count += buy_count
                key = CartsView().get_cache_key(user.id)
                carts_data = CartsView().get_carts_all_data(key)
                carts_count = len(carts_data)
            order.total_amount = total_amount
            order.total_count = total_count
            order.save()
            # commit transaction
            transaction.savepoint_commit(sid)
        # organize data return
        result = {
            "code":200,
            "data":{
                'saller': '剁手商城',
                'total_amount': total_amount,
                'order_id': order_id,
                'pay_url': self.pay_url(order_id, total_amount),
                'carts_count': carts_count,
            }
        }

        return JsonResponse(result)

    def pay_url(self, order_id, total_amount):
        gateway_url = "https://openapi-sandbox.dl.alipaydev.com/gateway.do?"
        # alipay方法返回的结果为查询字符串
        params = self.alipay.api_alipay_trade_page_pay(
            # order title
            subject=str(order_id),
            # order number
            out_trade_no=str(order_id),
            total_amount=str(total_amount),
            # async notifiy url
            return_url=settings.ALIPAY_RETURN_URL,
            # tongbu notify url
            notify_url=settings.ALIPAY_NOTIFY_URL,
        )
        return gateway_url + params

    def get_carts_dict(self, id):
        """
        filter dict that was selected in carts
        """
        return CartsView().get_carts_dict(id)

    def get_order_data(self, user, ty):
        orders_list = []
        if ty == "0":
            order_infos = OrderInfo.objects.filter(user_profile_id=user.id)
        else:
            order_infos = OrderInfo.objects.filter(user_profile_id=user.id, status=ty)
        for order in order_infos:
            order_goods = OrderGoods.objects.filter(order_info_id=order.order_id)
            order_sku = []
            for order_good in order_goods:
                tem = {
                    "id": order_good.sku.id,
                    "default_image_url": str(order_good.sku.default_image_url),
                    "name": order_good.sku.name,
                    "price": order_good.price,
                    "count": order_good.count,
                    "total_amount": order_good.price * order_good.count,


                    "sku_sale_attr_names": [i.name for i in SPUSaleAttr.objects.filter(spu_id=order_good.sku.spu.id)],
                    "sku_sale_attr_vals": [i.name for i in order_good.sku.sale_attr_value.all()]
                }
                order_sku.append(tem)
            tem_dic = {
                "order_id": order.order_id,
                "order_total_count": order.total_count,
                "order_total_amount": order.total_amount,
                "order_freight": order.freight,
                "address": {
                    "title": order.tag,
                    "address": order.address,
                    "mobile": order.receiver_mobile,
                    "receiver": order.receiver
                },
                "status": order.status,
                "order_sku": order_sku,
            "order_time": order.created_time.strftime("%Y-%m-%d %H:%M:%S")
            }
            orders_list.append(tem_dic)
        return orders_list


class PayResult(MyAlipay):
    def get(self, request, *args, **kwargs):
        """主动查询试图逻辑"""
        # 1. 调用主动查询接口获取支付结果
        out_trade_no = request.GET.get("out_trade_no")
        trade_no = request.GET.get("trade_no")
        total_amount = request.GET.get("total_amount")
        resp = self.alipay.api_alipay_trade_query(
            out_trade_no=out_trade_no,
            trade_no=trade_no
        )
        # get result of payment
        result = resp.get("trade_status")
        if result == "TRADE_SUCCESS":
            # update order's status in database
            try:
                order_info = OrderInfo.objects.get(order_id=out_trade_no)
            except Exception as e:
                return JsonResponse({"code":50105})
            order_info.status = 2
            order_info.save()
            resp = {
                "code": 200,
                "data": {
                    "order_id": out_trade_no,
                    "total_amount": total_amount
                }
            }
            return JsonResponse(resp)
        else:
            return JsonResponse({"code":50105})

    def post(self, request, *args, **kwargs):
        """ async notify url
         get result of payment, change the order's stutas
         1. get data from request body
         2. validate signature by using alipay's key
         3. change the order's stutas
         """
        request_data = {k:request.POST.get(k) for k in request.POST.keys()}
        # validate signature
        sign = request_data.pop("sign")
        result = self.alipay.verify(request_data, sign)
        if result:
            # validate pass
            status = request_data.get("trade_status")
            if status == "TRADE_SUCCESS":
                return JsonResponse({"code":200})
        else:
            return JsonResponse({"code": 10086, "error": "Illegal request"})
