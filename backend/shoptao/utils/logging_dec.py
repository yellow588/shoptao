import json

import jwt

from django.http import JsonResponse
from django.conf import settings
from user.models import UserProfile


def logging_check(func):
    def wrapper(self, request, *args, **kwargs):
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
        # token no pass{"code":403, "error":"xx"}
        return func(self, request, *args, **kwargs)
    return wrapper