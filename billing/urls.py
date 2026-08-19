from django.urls import path
from . import views

urlpatterns = [
    path('', views.bill_list, name='bill_list'),
    path('new/', views.bill_create, name='billing_create'),
    path('api/get-customer/<str:phone>/', views.get_customer, name='api_get_customer'),
    path('api/get-product/<int:pk>/', views.get_product, name='api_get_product'),
    path('api/save-bill/', views.save_bill, name='api_save_bill'),
    path('pdf/<int:pk>/', views.generate_pdf, name='generate_pdf'),
]
