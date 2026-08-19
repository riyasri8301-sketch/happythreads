from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Product, StockMovement
from django.db.models import Q, F, Sum

def admin_required(view_func):
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.role == 'admin' or request.user.is_superuser):
            messages.error(request, "Access denied. Admin only.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@login_required
def product_list(request):
    query = request.GET.get('q', '')
    cat = request.GET.get('category', '')
    
    products = Product.objects.all()
    if query:
        products = products.filter(Q(name__icontains=query) | Q(color__icontains=query))
    if cat:
        products = products.filter(category=cat)
        
    return render(request, 'products/product_list.html', {'products': products, 'query': query, 'cat': cat})

@login_required
@admin_required
def product_create(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        category = request.POST.get('category')
        size = request.POST.get('size')
        color = request.POST.get('color')
        price = request.POST.get('price')
        quantity = request.POST.get('quantity')
        
        p = Product.objects.create(
            name=name, category=category, size=size, color=color, price=price, quantity=quantity
        )
        StockMovement.objects.create(product=p, quantity_change=quantity, type='add', reference='Initial Stock')
        messages.success(request, f"Product {name} added successfully.")
        return redirect('product_list')
    return render(request, 'products/product_form.html')

@login_required
@admin_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.name = request.POST.get('name')
        product.category = request.POST.get('category')
        product.size = request.POST.get('size')
        product.color = request.POST.get('color')
        product.price = request.POST.get('price')
        product.save()
        messages.success(request, f"Product {product.name} updated.")
        return redirect('product_list')
    return render(request, 'products/product_form.html', {'product': product})

@login_required
@admin_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted.")
    return redirect('product_list')

@login_required
def stock_inventory(request):
    products = Product.objects.all().annotate(total_value=F('price') * F('quantity'))
    total_worth = products.aggregate(Sum('total_value'))['total_value__sum'] or 0
    return render(request, 'products/stock_inventory.html', {'products': products, 'total_worth': total_worth})

@login_required
@admin_required
def add_stock(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        qty = int(request.POST.get('quantity_change', 0))
        product.quantity += qty
        product.save()
        StockMovement.objects.create(product=product, quantity_change=qty, type='add', reference='Stock Adjustment')
        messages.success(request, f"Stock updated for {product.name}.")
        return redirect('stock_inventory')
    return redirect('stock_inventory')
