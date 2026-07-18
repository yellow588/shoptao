from django.urls import path
from . import views


urlpatterns = [
    # page of confirm order
    path('<str:username>/advance', views.AdvanceView.as_view()),
    # page of generate order
    path('<str:username>', views.OrderInfoView.as_view()),
    # page of payment async notify
    path('payment/result', views.PayResult.as_view()),
]