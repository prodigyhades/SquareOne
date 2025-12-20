from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('add-transaction/', views.add_transaction, name='add_transaction'),
    path('settle-debt/', views.settle_debt, name='settle_debt'),
    path('groups/create/', views.create_group, name='create_group'),
    path('groups/<int:group_id>/', views.group_detail, name='group_detail'),
    path('groups/<int:group_id>/add-expense/', views.group_add_expense, name='group_add_expense'),
    path('expenses/split-form/', views.get_split_form, name='get_split_form'),
    path('promise/extension/<int:promise_id>/', views.request_extension, name='request_extension'),
    path('promise/accept/<int:promise_id>/', views.accept_extension, name='accept_extension'),
    path('promise/reject/<int:promise_id>/', views.reject_extension, name='reject_extension'),
]
