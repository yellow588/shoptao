from django.urls import path
from . import views


urlpatterns = [
    path('register', views.register_view),
    path('active', views.active_view),
    path('<str:username>/address', views.AddressView.as_view()),
    # v1/users/username/address/id
    path('<str:username>/address/<int:id>', views.AddressView.as_view()),
    path('<str:username>/address/default', views.DefaultAddressView.as_view()),
    # http://127.0.0.1:8000/v1/users/sms/code
    path('sms/code', views.sms_views),
    # find password
    path('password/sms', views.find_sms_views),
    # verify email code
    path('password/verification', views.verify_email_code),
    # login weibo
    path('weibo/authorization', views.OAuthWeiBoUrlView.as_view()),
    path('weibo/users', views.OAuthWeiBoView.as_view()),
    path('weibo/users/binduser', views.OAuthWeiBoBindUserView.as_view()),
    # new password
    path('password/new', views.new_password),
    # change password
    path('<str:username>/password', views.ChangePwdView.as_view()),
]
