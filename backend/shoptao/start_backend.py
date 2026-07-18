from waitress import serve
from django.core.wsgi import get_wsgi_application
import os
import sys

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shoptao.settings')

application = get_wsgi_application()

if __name__ == '__main__':
    print("Starting Waitress server with WhiteNoise static files...")
    serve(
        application,
        host='0.0.0.0',
        port=8000,
        threads=4
    )
