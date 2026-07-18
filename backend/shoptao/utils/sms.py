"""
对接第三方短信平台接口
"""
import requests
import time
import base64
import hashlib
import random


class YunTongXunAPI:
    def __init__(self, account_sid, auth_token, app_id, template_id):
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.app_id = app_id
        self.template_id = template_id

    def get_url(self):
        return f"https://app.cloopen.com:8883/2013-12-26/Accounts/{self.account_sid}/SMS/TemplateSMS?sig={self.get_sig()}"

    def get_headers(self):
        s = self.account_sid + ":" + time.strftime("%Y%m%d%H%M%S")
        auth = base64.b64encode(s.encode()).decode()
        return {
            "Accept":"application/json",
            "Content-Type":"application/json;charset=utf-8",
            # "Content-Length":"256",
            "Authorization":auth
        }

    def get_body(self, phone, code):
        return {
            "to": phone,
            "appId": self.app_id,
            "templateId": self.template_id,
            "datas": [code, "10"]

        }

    def get_sig(self):
        """
        md5(accountid+shouquanlingpai+shijiancuo
        """
        s = self.account_sid + self.auth_token + time.strftime("%Y%m%d%H%M%S")
        m = hashlib.md5()
        m.update(s.encode())
        return m.hexdigest().upper()

    def run(self, phone, code):
        url = self.get_url()
        headers = self.get_headers()
        data = self.get_body(phone, code)
        return requests.post(url=url, headers=headers, json=data).json()



if __name__ == '__main__':
    y = YunTongXunAPI(
        account_sid="2c94811c9860a9c40199ce74d2cd386c",
        auth_token="60ebf60258b84ed1b1b84596be0c2e4f",
        app_id="2c94811c9860a9c40199ce74d4523873",
        template_id="1"
    )
    r = y.run("18583671075", random.randint(1000, 9999))
    print(r, type(r))