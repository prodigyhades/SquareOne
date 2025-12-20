from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('add-transaction/', views.add_transaction, name='add_transaction'),
    path('settle-debt/', views.settle_debt, name='settle_debt'),
    path('promise/extension/<int:promise_id>/', views.request_extension, name='request_extension'),
    path('promise/agree/<int:promise_id>/', views.agree_extension, name='agree_extension'),
]
