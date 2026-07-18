from shoptao.celery import app
from django.core.mail import send_mail
from django.conf import settings
from utils.sms import YunTongXunAPI


@app.task
def async_send_active_email(email, verify_url):
    """
    send active email
    """
    subject = "达达商城激活邮件"
    html_message = """尊敬的用户您好，请点击激活链接进行激活~~~
<a href="%s" target="_blank">点击</a>""" % verify_url
    send_mail(
        subject,
        "",
        "1836788702@qq.com",
        [email],
        html_message=html_message
    )

@app.task
def async_send_message(phone, code):
    sms_api = YunTongXunAPI(**settings.SMS_CONFIG)
    res = sms_api.run(phone, code)

@app.task
def async_send_find_email(email, username, code):
    subject = "达达商城密码找回邮件"
    message = """
尊敬的%s用户您好！
    欢迎使用达达商城。
    您的邮箱为:%s，您的验证码为:%s
    10分钟之内有效，请在有效期内验证找回密码！""" % (username, email, code)
    send_mail(
        subject,
        message,
        "1836788702@qq.com",
        [email]
    )