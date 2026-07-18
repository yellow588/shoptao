import json

from django.http import JsonResponse
from django.views import View
from django.conf import settings

from goods.models import Catalog, SKU, SPU, SKUImage, SPUSaleAttr, SaleAttrValue, SKUSpecValue
from utils.cache_dec import cache_check

# Create your views here.
class GoodsIndexView(View):
    def get(self, request):
        """
        index view
        {
            "code":200,
            "data":[
                {
                    "catalog_id":1,
                    "catalog_name":xxx,
                    "sku":[{},{},{}]
                }
            ],
            "baseUrl": xxx
        }
        """
        data = []
        all_catalog = Catalog.objects.all()
        for cata in all_catalog:
            cata_dict = {}
            cata_dict["catalog_id"] = cata.id
            cata_dict["catalog_name"] = cata.name
            # cata --> spu --> sku
            spu_ids = SPU.objects.filter(catalog=cata).values("id")
            sku_list = SKU.objects.filter(spu__in=spu_ids)[:3]
            sku = []
            for one_sku in sku_list:
                d = {
                    "skuid": one_sku.id,
                    "caption": one_sku.caption,
                    "name": one_sku.name,
                    "price": one_sku.price,
                    "image": str(one_sku.default_image_url)
                }
                sku.append(d)
            cata_dict["sku"] = sku

            data.append(cata_dict)

        result = {
            "code": 200,
            "data": data,
            "base_url": settings.PIC_URL
        }
        return JsonResponse(result)


class GoodsDetailView(View):
    """
    detail page display logic
    {"code":200,"data":[], "base_url":xxx}
    """
    @cache_check(key_prefix="gd", key_param="sku_id", cache="goods_detail", expire=60)
    def get(self, request, sku_id):
        print("--------data from MySQL---------")
        try:
            sku_item = SKU.objects.get(id=sku_id)
        except Exception as e:
            return JsonResponse({"code":10300, "error": "No this product"})
        data = {}
        # class1:class id  SKU-SPU-Calalog
        sku_catalog = sku_item.spu.catalog
        data["catalog_id"] = sku_catalog.id
        data["catalog_name"] = sku_catalog.name
        # sku
        data["name"] = sku_item.name
        data["caption"] = sku_item.caption
        data["price"] = sku_item.price
        data["image"] = str(sku_item.default_image_url)
        data["spu"] = sku_item.spu.id
        # detail image
        img_query = SKUImage.objects.filter(sku=sku_item)
        if img_query:
            data["detail_image"] = str(img_query[0].image)
        else:
            data["detail_image"] = ""
        # 销售属性值的id列表和name列表
        attr_value_query = sku_item.sale_attr_value.all()
        data["sku_sale_attr_val_id"] = [i.id for i in attr_value_query]
        data["sku_sale_attr_val_names"] = [i.name for i in attr_value_query]
        # 销售属性名的id列表和name列表
        attr_name_query = SPUSaleAttr.objects.filter(spu=sku_item.spu)
        data["sku_sale_attr_id"] = [i.id for i in attr_name_query]
        data["sku_sale_attr_names"] = [i.name for i in attr_name_query]
        # 销售属性和销售属性值的对应关系
        sku_all_sale_attr_vals_id = {}
        sku_all_sale_attr_vals_name = {}
        for _id in data["sku_sale_attr_id"]:
            sku_all_sale_attr_vals_id[_id] = []
            sku_all_sale_attr_vals_name[_id] = []
            item_query = SaleAttrValue.objects.filter(spu_sale_attr=_id)
            for item in item_query:
                sku_all_sale_attr_vals_id[_id].append(item.id)
                sku_all_sale_attr_vals_name[_id].append(item.name)
        data["sku_all_sale_attr_vals_id"] = sku_all_sale_attr_vals_id
        data["sku_all_sale_attr_vals_name"] = sku_all_sale_attr_vals_name
        # 类6和类7：规格属性名和规格属性值
        spec = {}
        spec_query = SKUSpecValue.objects.filter(sku=sku_item)
        for spec_obj in spec_query:
            value = spec_obj.name
            key = spec_obj.spu_spec.name
            spec[key] = value
        data["spec"] = spec

        result = {
            "code": 200,
            "data": data,
            "base_url": settings.PIC_URL
        }


        return JsonResponse(result)


class GoodsCatalogView(View):
    @cache_check(key_prefix="gd", key_param="catalog_id", cache="goods_detail", expire=60)
    def get(self, request, catalog_id):
        page = request.GET.get("page", 1)
        launched = request.GET.get("launched", True)
        if launched == "true":
            launched = True
        else:
            launched = False
        data = []

        spus = SPU.objects.filter(catalog_id=catalog_id)
        for spu in spus:
            skus = SKU.objects.filter(spu_id=spu.id, is_launched=launched)
            for sku in skus:
                data.append({
                    "skuid": sku.id,
                    "name": sku.name,
                    "price": sku.price,
                    "image": str(sku.default_image_url),
                })

        result = {
            "code": 200,
            "data": data,
            "paginator": {
                "pagesize": 5,
                "total": len(data)
            },
            "base_url": settings.PIC_URL
        }

        return JsonResponse(result)


class GoodsSkuView(View):
    def post(self, request):
        data = json.loads(request.body)
        sku_id = data.get("skuid")
        spu_id = data.get("spuid")
        #del data["skuid"]
        del data["spuid"]
        sku_attr_value = []
        for v in data.values():
            try:
                s = SaleAttrValue.objects.get(id=v)
            except Exception as e:
                return JsonResponse({"code": 400, "data": "no this attr value"})
            sku_attr_value.append(s.name)
        cmd_s = "sku = SKU.objects"
        cmd_m = ""
        for sku_attr in sku_attr_value:
            cmd_m += ".filter(sale_attr_value__name='%s'"%sku_attr + ")"
        cmd_e = ".first()"
        cmd = cmd_s + cmd_m + cmd_e
        scope = {}
        exec(cmd, globals(), scope)
        sku = scope.get('sku')
        return JsonResponse({"code":200, "data": str(sku.id) if sku else "", "base_url": settings.PIC_URL})
