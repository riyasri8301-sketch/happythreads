from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin-django/', admin.site.urls), # Renamed to avoid overlap with our custom admin urls
    path('', include('accounts.urls')),
    path('products/', include('products.urls')),
    path('billing/', include('billing.urls')),
    path('reports/', include('reports.urls')),
    path('expenses/', include('expenses.urls')),
    path('', lambda request: redirect('dashboard'), name='root_redirect'), # Placeholder/Root
]

# Add redirect for root
from django.shortcuts import redirect
