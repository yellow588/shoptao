import os
from celery import Celery
from django.conf import settings


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "shoptao.settings")

app = Celery("shoptao", broker="redis://:@127.0.0.1:6379/2")

app.autodiscover_tasks(settings.INSTALLED_APPS)