from django.urls import path
from . import views

app_name = 'requests'  # Это обязательно!

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('create/', views.create_request, name='create_request'),
    path('dispatcher/', views.dispatcher_panel, name='dispatcher_panel'),
    path('master/', views.master_panel, name='master_panel'),
    path('assign/<int:request_id>/', views.assign_master, name='assign_master'),
    path('take/<int:request_id>/', views.take_request, name='take_request'),
    path('complete/<int:request_id>/', views.complete_request, name='complete_request'),
    path('cancel/<int:request_id>/', views.cancel_request, name='cancel_request'),
    path('status/<int:request_id>/', views.get_request_status, name='get_request_status'),
]