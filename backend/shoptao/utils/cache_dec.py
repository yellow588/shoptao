"""
    进阶版的装饰器[可传参]
"""
from django.core.cache import caches


def cache_check(**cache_kwargs):
    def _cache_check(func):
        def wrapper(self, request, *args, **kwargs):
            """
            装饰增强的逻辑

            构建可传参的装饰器：自定义缓存key
            :cache_kwargs 将装饰器的参数打包成字典
            :func 被装饰的方法
            :param self request *args **kwargs get方法的参数

            """
            CACHES = caches['default']
            if 'cache' in cache_kwargs:
                CACHES = caches[cache_kwargs['cache']]
            # key:gd1
            key = f'{cache_kwargs["key_prefix"]}{kwargs[cache_kwargs["key_param"]]}'
            # 先看Redis中是否有缓存
            response = CACHES.get(key)
            if response:
                print("------data from Redis-----")
                return response
            value = func(self, request, *args, **kwargs)
            exp = cache_kwargs.get('expire', 300)
            CACHES.set(key, value, exp)

            return value
        return wrapper
    return _cache_check