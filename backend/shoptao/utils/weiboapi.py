"""
第三方微博登录接口
"""
from urllib.parse import urlencode

class OAuthWeiBoApi:
    def __init__(self, app_key, app_secret, redirect_uri):
        self.app_key = app_key
        self.app_secret = app_secret
        self.redirect_uri = redirect_uri

    def get_grant_url(self):
        params = {
            "client_id": self.app_key,
            "redirect_uri": self.redirect_uri,
            "response_type": "code"
        }
        return "https://api.weibo.com/oauth2/authorize?" + urlencode(params)


if __name__ == '__main__':
    config = {
        "app_key": "422612047",
        "app_secret": "69a120a49b804e4e107b5c04df72dae7",
        "redirect_uri": "http://192.168.159.129:7000/shoptao/templates/callback.html",
    }
    wei = OAuthWeiBoApi(**config)
    print(wei.get_grant_url())