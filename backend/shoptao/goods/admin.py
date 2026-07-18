from django.contrib import admin
from .models import *
from django.core.cache import caches

# Register your models here.
GOODS_INDEX_CACHE = caches['goods_index']
GOODS_DETAIL_CACHE = caches['goods_detail']

@admin.register(SKU)
class SKUAdmin(admin.ModelAdmin):
    # rewrite the save_model() in ModelAdmin
    def save_model(self, request, obj, form, change):
        # execute father's method update data in mysql
        super().save_model(request, obj, form, change)
        # clear cache
        GOODS_INDEX_CACHE.clear()
        print("When update data clear index page cache")
        # clear detail page's cache
        key = f"gd{obj.id}"
        GOODS_DETAIL_CACHE.delete(key)
        print("When update data clear detail page cache")

    def delete_model(self, request, obj):
        super().delete_model(request, obj)
        GOODS_INDEX_CACHE.clear()
        # clear detail page's cache
        key = f"gd{obj.id}"
        GOODS_DETAIL_CACHE.delete(key)
        print("When delete data clear detail page cache")


admin.site.register(SPU)
admin.site.register(SaleAttrValue)
admin.site.register(Catalog)
admin.site.register(Brand)
admin.site.register(SPUSaleAttr)
admin.site.register(SKUImage)
admin.site.register(SPUSpec)
admin.site.register(SKUSpecValue)
