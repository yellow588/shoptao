"""
权限校验基类
"""
import jwt
import json
from django.views import View
from django.conf import settings
from django.http import JsonResponse
from user.models import UserProfile



class BaseView(View):
    def dispatch(self, request, *args, **kwargs):
        # token validate
        token = request.META.get("HTTP_AUTHORIZATION")
        if not token:
            return JsonResponse({"code": 403, "error": "Please Login"})

        try:
            # payload:{"exp":xx, "username":"zxx"}
            payload = jwt.decode(token, key=settings.JWT_TOKEN_KEY, algorithms="HS256")
        except Exception as e:
            return JsonResponse({"code": 403, "error": "Please Login"})

        username = payload.get("username")
        try:
            user = UserProfile.objects.get(username=username)
        except:
            return JsonResponse({"code": 403, "error": "Please Login"})
        request.myuser = user
        data_loads = None
        if request.body:
            data_loads = json.loads(request.body)
        request.data = data_loads

        return super().dispatch(request, *args, **kwargs)