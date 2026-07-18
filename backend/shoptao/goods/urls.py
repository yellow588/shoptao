from django.urls import path
from . import views
from django.views.decorators.cache import cache_page


urlpatterns = [
    # v1/users/index
    path('index', cache_page(300, cache='goods_index')(views.GoodsIndexView.as_view())),
    # detail page
    path('detail/<int:sku_id>', views.GoodsDetailView.as_view()),
    # view more
    path('catalogs/<int:catalog_id>', views.GoodsCatalogView.as_view()),
    # change sku in detail page
    path('sku', views.GoodsSkuView.as_view()),
]