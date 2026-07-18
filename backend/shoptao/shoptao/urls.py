"""
URL configuration for shoptao project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from django.conf import settings
from django.views.static import serve
from . import views
from dtoken import views as token_views

urlpatterns = [
    path('v1/admin/', admin.site.urls),
    # register
    path('v1/users/', include('user.urls')),
    # login
    path('v1/tokens', token_views.tokens),
    # goods
    path('v1/goods/', include('goods.urls')),
    # carts
    path('v1/carts/', include('carts.urls')),
    # orders
    path('v1/orders/', include('orders.urls')),
]

# 始终提供媒体文件服务，无论 DEBUG 模式
def media_serve(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT)

urlpatterns += [
    path('v1/media/<path:path>', media_serve),
]
