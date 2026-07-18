import base64
import hashlib
import json
import jwt
import time
import random
import requests

from django.views import View
from django.http import JsonResponse
from django.conf import settings
from django.core.cache import caches
from django.db import transaction

from .models import UserProfile, Address, WeiBoProfile
from .tasks import async_send_active_email, async_send_message, async_send_find_email
# from utils.logging_dec import logging_check
from utils.baseview import BaseView
# from utils.sms import YunTongXunAPI
from carts.views import CartsView
from utils import weiboapi

# Create your views here.

CODE_CACHE = caches["default"]
SMS_CACHE = caches["sms"]
# http://127.0.0.1/v1/users/register
def register_view(request):
    """
    注册功能视图逻辑
    1.获取请求体数据[request.body]
    2.数据校验（我们不做）
    3.检查用户是否已经存在
        3.1 已存在：直接返回错误码状态 10100
        3.2 不存在：处理密码，存入数据表
    4. 生成token
    5. 返回正确响应
    """
    data = json.loads(request.body)
    uname = data.get("uname")
    password = data.get("password")
    email = data.get("email")
    phone = data.get("phone")
    # get sms validate code
    verify = data.get("verify")
    expire_key = f"sms_expire_{phone}"
    redis_code = SMS_CACHE.get(expire_key)
    if not redis_code:
        return JsonResponse({"code": 10108, "error": "code expired, please get code again"})

    if verify != str(redis_code):
        return JsonResponse({"code": 10109, "error": "code error, please input code again"})

    old_users = UserProfile.objects.filter(username=uname)
    if old_users:
        return JsonResponse({"code": 10100, "error": "The username is existed"})

    # insert into databases
    m = hashlib.md5()
    m.update(password.encode())
    pwd_md5 = m.hexdigest()
    # kaolv bingfa
    try:
        user = UserProfile.objects.create(username=uname, password=pwd_md5, email=email, phone=phone)
    except Exception as e:
        return JsonResponse({"code": 10100, "error": "The username is existed"})

    # generate token
    token = make_token(uname)
    
    # send active ve.htmlff                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         
    # active link: http://xxx/activ.html?code=xxxx
    # code: base64(b"1016_zhaoliying")
    # second development try
    try:
        verify_url = get_verify_url(uname)
        # send active email
        async_send_active_email.delay(email, verify_url)
    except Exception as e:
        print("send email error:", e)

    # 购物车数据合并
    offline_data = data.get("carts")
    carts_count = CartsView().merge_carts(offline_data, user.id)

    # return data
    result = {
        "code": 200,
        "username": uname,
        "token": token,
        "carts_count": carts_count,
    }
    return JsonResponse(result)

def active_view(request):
    """
    邮件激活视图逻辑
    1.获取查询字符串code
    2.校验code[Redis]
    3.激活用户
    4.清除Redis对应的缓存
    5.组织数据返回
    """
    code = request.GET.get("code")
    if not code:
        return JsonResponse({"code":10102, "error": "Not code"})
    number, uname = base64.urlsafe_b64decode(code).decode().split("_")
    key = f"active_email_{uname}"
    redis_num = CODE_CACHE.get(key)
    if number != redis_num:
        return JsonResponse({"code":10103,"error":"Code error"})
    try:
        user = UserProfile.objects.get(username=uname, is_active=False)
    except Exception as e:
        print("Active error:", e)
        return JsonResponse({"code": 10104, "error": "Username error"})
    user.is_active = True
    user.save()
    # clear cache
    CODE_CACHE.delete(key)
    return JsonResponse({"code": 200, "data": "active successfully"})


class AddressView(BaseView):
    # @logging_check
    def get(self, request, username):
        """
        huo qu shou jian dizhi
        """
        address = Address.objects.filter(user_profile=request.myuser, is_active=True)
        datalist = []
        for d in address:
            datalist.append({
                'id': d.id,
                'address': d.address,
                'receiver': d.receiver,
                'receiver_mobile': d.receiver_mobile,
                'tag': d.tag,
                'postcode': d.postcode,
                'is_default': d.is_default,
            })
        res = {
            "code": 200,
            "addresslist": datalist
        }
        return JsonResponse(res)

    # @logging_check
    def post(self, request, username):
        receiver = request.data.get("receiver")
        receiver_phone = request.data.get("receiver_phone")
        address = request.data.get("address")
        postcode = request.data.get("postcode")
        tag = request.data.get("tag")

        old_address = Address.objects.filter(user_profile=request.myuser, is_active=True)
        is_default = False
        if not old_address:
            is_default = True

        Address.objects.create(
            user_profile=request.myuser,
            receiver=receiver,
            address=address,
            postcode=postcode,
            receiver_mobile=receiver_phone,
            tag=tag,
            is_default=is_default,

        )

        return JsonResponse({"code":200, "data":"新增地址成功!"})

    # @logging_check
    def put(self, request, username, id):
        """
        修改地址视图逻辑
        1.获取请求体的数据[request.body]
        2.一查询需要修改的地址[id user]
        3.二改 三保存
        4.返回响应
        """
        receiver = request.data.get("receiver")
        receiver_mobile = request.data.get("receiver_mobile")
        address = request.data.get("address")
        tag = request.data.get("tag")

        try:
            address_obj = Address.objects.get(user_profile=request.myuser, id=id)
        except:
            return JsonResponse({"code":10102, "error":"Address error"})
        address_obj.receiver = receiver
        address_obj.receiver_mobile = receiver_mobile
        address_obj.address = address
        address_obj.tag = tag
        address_obj.save()
        return JsonResponse({"code":200, "data":"地址修改成功！"})

    # @logging_check
    def delete(self, request, username, id):
        """
        删除地址视图逻辑
        前提：默认地址不能删除
        1.获取请求体的数据[id]
        2.一查：查询改地址对象
        3.二改：判断是否为默认地址[add.is_default]
            是默认地址：不能删，直接返回
            非默认地址：is_active=False 三保存
        4.返回响应
        """
        address_id = request.data.get("id")
        try:
            address = Address.objects.get(user_profile=request.myuser, id=address_id, is_active=True)
        except Exception as e:
            print("delete address error:", e)
            return JsonResponse({"code":10104, "error":"Get address error"})

        if address.is_default:
            return JsonResponse({"code":10105, "error":"Default address is not allowed delete"})

        address.is_active = False
        address.save()
        return JsonResponse({"code":200,"data":"删除地址成功!"})


class DefaultAddressView(BaseView):
    # @logging_check
    def post(self, request, username):
        """
        设置默认地址视图逻辑
        1.获取请求体数据[地址id]
        2.一查二改三保存
            2.1把现地址设置为默认
            2.2把原来默认地址设置为非默认
        3.返回响应
        """
        # 开启事务
        with transaction.atomic():
            # 创建存储点
            sid = transaction.savepoint()
            # 将原来默认地址设置为非默认
            try:
                old_default = Address.objects.get(is_default=True, user_profile=request.myuser, is_active=True)
                old_default.is_default = False
                old_default.save()
                uid = request.data.get("id")
                # 将现在地址设置为默认地址
                new_default = Address.objects.get(id=uid, user_profile=request.myuser, is_active=True)
                new_default.is_default = True
                new_default.save()
            except Exception as e:
                print("default address error:", e)
                # 中间状态，回滚
                transaction.savepoint_rollback(sid)
                return JsonResponse({"code":10106, "error":"setting default address error"})
            # 提交事务
            transaction.savepoint_commit(sid)
        return JsonResponse({"code":200,"data":"设为默认成功！"})


class ChangePwdView(BaseView):
    def post(self, request, username):
        data = request.data
        oldpassword = data.get("oldpassword")
        password1 = data.get("password1")
        password2 = data.get("password2")
        if password1 != password2:
            return JsonResponse({"code":10101, "error":"password1 != password2"})
        user = request.myuser
        m = hashlib.md5()
        m.update(oldpassword.encode())
        md5_pwd_old = m.hexdigest()
        if md5_pwd_old != user.password:
            return JsonResponse({"code": 10102, "error": "password error"})
        m2 = hashlib.md5()
        m2.update(password1.encode())
        user.password = m2.hexdigest()
        user.save()
        return JsonResponse({"code":200, "data": "修改成功"})


class OAuthWeiBoUrlView(View):
    def get(self, request):
        weibo_api = weiboapi.OAuthWeiBoApi(**settings.WEIBO_CONFIG)
        oauth_url = weibo_api.get_grant_url()

        return JsonResponse({"code": 200, "oauth_url": oauth_url})


class OAuthWeiBoView(View):
    def get(self, request):
        code = request.GET.get("code")
        offline_data = request.GET.get("carts")
        if not code:
            return JsonResponse({"code": 10110, "error": "Not code"})
        post_url = "https://api.weibo.com/oauth2/access_token"
        post_data = {
            "client_id": settings.WEIBO_CONFIG.get("app_key"),
            "client_secret": settings.WEIBO_CONFIG.get("app_secret"),
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.WEIBO_CONFIG.get("redirect_uri")
         }
        res = requests.post(post_url, data=post_data).json()
        wuid = res.get("uid")
        access_token = res.get("access_token")
        # does the wuid exists by query in weibo table
        # 1.not exists, the user first scan qrcode
        # 2. exists, the user not first scan qrcode, don't kwon is bind
        #   2.1 has bind[200]
        #   2.2 not bind[201]
        try:
            weibo_user = WeiBoProfile.objects.get(wuid=wuid)
        except Exception as e:
            print("Get weibo user error:", e)
            # first scan qrcode
            WeiBoProfile.objects.create(wuid=wuid, access_token=access_token)
            return JsonResponse({"code": 201, "uid": wuid})
        user = weibo_user.user_profile
        if user:
            # 购物车数据合并
            carts_count = CartsView().merge_carts(offline_data, user.id)
            # has bind[200]
            result = {
                "code": 200,
                "username": user.username,
                "token": make_token(user.username),
                "carts_count": carts_count
            }
            return JsonResponse(result)

        return JsonResponse({"code": 201, "uid": wuid})

    def post(self, request):
        """
        bind register user
        1.get data from request body
        2.insert data into user table
        3.update data from weibo table
        transaction
        """
        data = json.loads(request.body)
        username = data.get("username")
        password = data.get("password")
        phone = data.get("phone")
        email = data.get("email")
        wuid = data.get("uid")

        try:
            user = UserProfile.objects.get(username=username)
            return JsonResponse({"code": 10111, "error": "username has existed"})
        except Exception as e:
            print("get user error:", e)

        with transaction.atomic():
            sid = transaction.savepoint()
            m = hashlib.md5()
            m.update(password.encode())
            md5_password = m.hexdigest()
            try:
                user = UserProfile.objects.create(
                    username=username,
                    password=md5_password,
                    email=email,
                    phone=phone
                )
                weibo_user = WeiBoProfile.objects.get(wuid=wuid)
                weibo_user.user_profile = user
                weibo_user.save()
            except Exception as e:
                print("bind register failed, database error:", e)
                transaction.savepoint_rollback(sid)
                return JsonResponse({"code": 10112, "error": "Please try again!"})

            # submit trasaction
            transaction.savepoint_commit(sid)

        # send active email
        verify_url = get_verify_url(username)
        async_send_active_email(email, verify_url)
        # 购物车数据合并
        offline_data = data.get("carts")
        carts_count = CartsView().merge_carts(offline_data, user.id)
        result = {
            "code": 200,
            "username": username,
            "token": make_token(username),
            "carts_count": carts_count
        }
        return JsonResponse(result)


class OAuthWeiBoBindUserView(View):

    def post(self, request):
        data = json.loads(request.body)
        password = data.get("password")
        uid = data.get("uid")
        username = data.get("username")
        if not password or not username or not uid:
            return JsonResponse({"code": 10110, "error": "Please try again!"})
        try:
            weibo = WeiBoProfile.objects.get(wuid=uid)
        except Exception as e:
            return JsonResponse({"code": 10110, "error": "Please try again!"})
        h = hashlib.md5()
        h.update(password.encode())
        md5_pwd = h.hexdigest()
        try:
            user = UserProfile.objects.get(username=username, password=md5_pwd)
        except Exception as e:
            return JsonResponse({"code": 10111, "error": "username not existed"})
        
        weibo.user_profile = user
        weibo.save()
        # 购物车数据合并
        offline_data = data.get("carts")
        carts_count = CartsView().merge_carts(offline_data, user.id)
        result = {
            "code": 200,
            "username": username,
            "token": make_token(username),
            "carts_count": carts_count
        }
        return JsonResponse(result)


def sms_views(request):
    """
    short message validate
    """
    # 1. get request body's data[phone]
    # 2. call api of send message
    phone = json.loads(request.body).get("phone")
    code = random.randint(1000, 9999)

    # 3 minites
    key = f"sms_{phone}"
    redis_code = SMS_CACHE.get(key)
    if redis_code:
        return JsonResponse({"code": 10107, "error": "1 times within 3 minutes"})

    # celery async send msg
    async_send_message.delay(phone, code)
    # 存入Redis控制短信发送频率：有效期3分钟
    SMS_CACHE.set(key, code, 180)
    # 存入Redis控制验证码的有效期：有效期10分钟
    expire_key = f"sms_expire_{phone}"
    SMS_CACHE.set(expire_key, code, 600)

    return JsonResponse({"code":200, "data":"Message send successfully"})

def find_sms_views(request):
    data = json.loads(request.body)
    username = data.get("username")
    email = data.get("email")
    if not username or not email:
        return JsonResponse({"code": 10010, "error": "username and email is required"})
    try:
        UserProfile.objects.get(username=username, email=email)
    except Exception as e:
        return JsonResponse({"code": 10101, "error": "user or email error"})

    # async send find email
    code = str(random.randint(100000, 999999))
    async_send_find_email.delay(email, username, code)
    key = f"verify_email_{email}"
    CODE_CACHE.set(key, code, 600)
    return JsonResponse({"code":200, "data": "邮件发送成功"})

def verify_email_code(request):
    data = json.loads(request.body)
    email = data.get("email")
    code = data.get("code")
    key = f"verify_email_{email}"
    cache_code = CODE_CACHE.get(key)
    if not cache_code:
        return JsonResponse({"code": 10101, "error": "code expired"})
    if cache_code != code:
        return JsonResponse({"code": 10102, "error": "code error"})
    return JsonResponse({"code": 200, "data": "验证码通过", "email": email})

def new_password(request):
    data = json.loads(request.body)
    email = data.get("email")
    password1 = data.get("password1")
    password2 = data.get("password2")
    username = data.get("username")
    if not username or not email or not password1 or not password2:
        return JsonResponse({"code": 10101, "error": "set password error"})
    if password1 != password2:
        return JsonResponse({"code": 10102, "error": "password1 != password2"})
    # md5
    m = hashlib.md5()
    m.update(password1.encode("utf8"))
    pwd_md5 = m.hexdigest()
    try:
        user = UserProfile.objects.get(username=username, email=email)
    except Exception as e:
        return JsonResponse({"code": 10101, "error": "user not exist"})
    user.password = pwd_md5
    user.save()
    # clear cache
    key = f"verify_email_{email}"
    CODE_CACHE.delete(key)
    return JsonResponse({"code": 200, "data": "OK"})

def make_token(uname, expire=3600*24):
    """
    generate token
    :param uname:
    :return: token
    """
    payload = {
        "exp": int(time.time()) + expire,
        "username": uname,
    }
    key = settings.JWT_TOKEN_KEY
    return jwt.encode(payload, key, algorithm='HS256').decode()

def get_verify_url(uname):
    code_num = "%d" % random.randint(1000, 9999)
    code = f"{code_num}_{uname}"
    code = base64.urlsafe_b64encode(code.encode()).decode()
    # save random num
    key = f"active_email_{uname}"
    CODE_CACHE.set(key, code_num, 86400 * 3)

    return f"{settings.DADA_HOST_URL}/shoptao/templates/active.html?code={code}"

