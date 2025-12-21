"""
Core App URL Routing
Maps specific URL paths (like /dashboard, /login) to the corresponding view functions in the core app.
"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('integration/debug/analytics/', views.debug_analytics_view, name='debug_analytics'),
    path('add-transaction/', views.add_transaction, name='add_transaction'),
    path('settle-debt/', views.settle_debt, name='settle_debt'),
    path('groups/create/', views.create_group, name='create_group'),
    path('groups/<int:group_id>/', views.group_detail, name='group_detail'),
    path('groups/<int:group_id>/add-expense/', views.group_add_expense, name='group_add_expense'),
    path('groups/<int:group_id>/add-member-form/', views.get_add_member_form, name='get_add_member_form'),
    path('groups/<int:group_id>/add-member/', views.add_group_member, name='add_group_member'),
    path('groups/<int:group_id>/delete/', views.delete_group, name='delete_group'),
    path('expenses/split-form/', views.get_split_form, name='get_split_form'),
    path('request-extension/<int:promise_id>/', views.request_extension, name='request_extension'),
    path('accept-extension/<int:promise_id>/', views.accept_extension, name='accept_extension'),
    path('reject-extension/<int:promise_id>/', views.reject_extension, name='reject_extension'),
    
    # Lists

    path('groups/', views.group_list, name='group_list'),
    path('promises/', views.promise_list, name='promise_list'),
    path('synergies/', views.synergy_list, name='synergy_list'),
    
    path('signup/', views.signup, name='signup'),
]
