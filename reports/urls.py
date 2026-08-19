from django.urls import path
from . import views

urlpatterns = [
    path('sales/', views.sales_reports, name='sales_reports'),
    path('stock-worth/', views.stock_worth, name='stock_worth'),
]
