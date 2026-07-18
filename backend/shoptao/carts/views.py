import json

from django.http import JsonResponse
from django.core.cache import caches
from django.conf import settings

from goods.models import SKU
from utils.baseview import BaseView


CARTS_CACHE = caches["carts"]
# Create your views here.
class CartsView(BaseView):
    def get(self, request, username):
        user = request.myuser
        cache_key = self.get_cache_key(user.id)
        carts_data = self.get_carts_all_data(cache_key)
        skus_list = self.get_skus_list(carts_data)

        result = {
            "code": 200,
            "data": skus_list,
            "base_url": settings.PIC_URL
        }
        return JsonResponse(result)

    def post(self, request, username):
        """
        1. request body data[sku_id, count]
        2. detect is upload status[sku model]
        3. validate stocks
        4. save in redis
        5.return data
        """
        data = request.data
        sku_id = data.get("sku_id")
        count = int(data.get("count"))
        # 1.上下架状态[sku - is_launched]
        try:
            sku = SKU.objects.get(id=sku_id, is_launched=True)
        except Exception as e:
            return JsonResponse({"code":10400, "error":"该商品已下架!"})
        # 2.库存量[sku - stock]
        if count > sku.stock:
            return JsonResponse({"code":10401, "error":"库存量不足!"})
        # 3 存入Redis数据库
        # 3.1获取该用户现在购物车所有数据
        user = request.myuser
        cache_key = self.get_cache_key(user.id)
        carts_data = self.get_carts_all_data(cache_key)
        # 3.2数据合并
        # {} ---> {1:[5,1]}
        #{2:[1,1]} ---> {2:[1,1], 1:[5,1]}
        #{1:[1,1]} ---> {1:[6,1]}
        if not carts_data:
            li = [count, 1]
        else:
            li = carts_data.get(sku_id)
            if not li:
                # no need merge
                li = [count, 1]
            else:
                # need merge
                old_count = li[0]
                new_count = count + old_count
                if new_count > sku.stock:
                    return JsonResponse({"code":10402, "error":"库存量不足!"})
                li = [new_count, 1]

        # put in redis
        carts_data[sku_id] = li
        CARTS_CACHE.set(cache_key, carts_data)

        result = {
            "code":200,
            "data":{"carts_count": len(carts_data)},
            "base_url": settings.PIC_URL
        }

        return JsonResponse(result)

    def put(self, request, username):
        user = request.myuser
        data = request.data
        cache_key = self.get_cache_key(user.id)
        carts_data = self.get_carts_all_data(cache_key)
        if not carts_data:
            return JsonResponse({"code":10400, "error":"no carts"})
        sku_id = data.get("sku_id")
        state = data.get("state")
        if state == "select":
            carts_data[sku_id][1] = 1
        elif state == "unselect":
            carts_data[sku_id][1] = 0
        elif state == "selectall":
            for _sku_id in carts_data.keys():
                carts_data[_sku_id][1] = 1
        elif state == "unselectall":
            for _sku_id in carts_data.keys():
                carts_data[_sku_id][1] = 0
        elif state == "add":
            try:
                sku = SKU.objects.get(id=sku_id, is_launched=True)
                if sku.stock > carts_data[sku_id][0]:
                    carts_data[sku_id][0] += 1
            except Exception as e:
                return JsonResponse({"code": 10400, "error": "该商品已下架!"})
        elif state == "del":
            if carts_data[sku_id][0] > 1:
                carts_data[sku_id][0] -= 1
        else:
            return JsonResponse({"code": 10401, "error":"no carts"})

        CARTS_CACHE.set(cache_key, carts_data)
        skus_list = self.get_skus_list(carts_data)

        result = {
            "code":200,
            "data": skus_list,
            "base_url": settings.PIC_URL
        }

        return JsonResponse(result)

    def delete(self, request, username):
        user = request.myuser
        cache_key = self.get_cache_key(user.id)
        carts_data = self.get_carts_all_data(cache_key)
        sku_id = request.data.get("sku_id")
        del carts_data[str(sku_id)]
        CARTS_CACHE.set(cache_key, carts_data)
        count = len(carts_data)

        result = {
            "code":200,
            "data": {"carts_count": count},
            "base_url": settings.PIC_URL
        }

        return JsonResponse(result)

    def get_cache_key(self, user_id):
        """
        generate cache key
        """
        return f"carts_{user_id}"

    def get_carts_all_data(self, cache_key):
        """
        get this user's all carts data
        """
        data = CARTS_CACHE.get(cache_key)
        if not data:
            return {}
        return data

    def merge_carts(self, offline_data, user_id):
        """
        merge carts data
        :param offline_data: [{},{}]
        :return: counts of goods type after merge
        """
        cache_key = self.get_cache_key(user_id)
        carts_data = self.get_carts_all_data(cache_key)
        # carts_data:{"1":[5,1], "2":[8,1]}
        # offline_data:[{"id":1,"count":5},{"id":3,"count":6}]

        if type(offline_data) is str:
            offline_data = json.loads(offline_data)

        if not offline_data:
            return len(carts_data)

        for suk_dict in offline_data:
            sku_id = suk_dict.get("id")
            count = int(suk_dict.get("count"))
            if sku_id in carts_data:
                carts_data[sku_id][0] += count
            else:
                carts_data[sku_id] = [count, 1]
        # update to redis after merge done
        CARTS_CACHE.set(cache_key, carts_data)
        # and return goods quantities of after merge
        return len(carts_data)

    def get_skus_list(self, carts_data):
        skus_query = SKU.objects.filter(id__in=carts_data.keys())
        skus_list = []
        for sku in skus_query:
            # {'1': [6, 1], '2': [13, 1]}
            value_query = sku.sale_attr_value.all()
            tem_dic = {
                "id": sku.id,
                "name": sku.name,
                "count": carts_data[str(sku.id)][0],
                "selected": carts_data[str(sku.id)][1],
                "default_image_url": str(sku.default_image_url),
                "price": sku.price,
                "sku_sale_attr_name": [i.spu_sale_attr.name for i in value_query],
                "sku_sale_attr_val": [i.name for i in value_query]
            }
            skus_list.append(tem_dic)
        return skus_list

    def get_carts_dict(self, id):
        cache_key = self.get_cache_key(id)
        carts_data = self.get_carts_all_data(cache_key)
        return {k:v for k,v in carts_data.items() if v[1] == 1}

    def del_carts_dict(self, id):
        """
            清除购物车中已转化为有效订单的商品数据
        """
        cache_key = self.get_cache_key(id)
        carts_data = self.get_carts_all_data(cache_key)
        carts_dic = carts_data.copy()
        for k, v in carts_data.items():
            if v[1] == 1:
                del carts_dic[str(k)]
        # update to redis
        CARTS_CACHE.set(cache_key, carts_dic)

        return len(carts_dic)