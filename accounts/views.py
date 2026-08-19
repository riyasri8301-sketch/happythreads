from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import User

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(username=u, password=p)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, 'accounts/login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def dashboard_view(request):
    # This will be common for both admin and staff, but content will differ
    from products.models import Product
    from billing.models import Bill
    from django.db.models import Sum
    import datetime

    today = datetime.date.today()
    
    context = {
        'total_products': Product.objects.count(),
        'total_stock': Product.objects.aggregate(Sum('quantity'))['quantity__sum'] or 0,
        'today_sales': Bill.objects.filter(date=today).aggregate(Sum('grand_total'))['grand_total__sum'] or 0,
        'total_bills': Bill.objects.filter(date=today).count(),
        'low_stock_products': Product.objects.filter(quantity__lt=10),
        'recent_bills': Bill.objects.order_by('-created_at')[:5],
    }
    
    # Chart data (last 7 days)
    last_7_days = []
    sales_data = []
    for i in range(6, -1, -1):
        d = today - datetime.timedelta(days=i)
        last_7_days.append(d.strftime('%b %d'))
        val = Bill.objects.filter(date=d).aggregate(Sum('grand_total'))['grand_total__sum'] or 0
        sales_data.append(float(val))
    
    context['chart_labels'] = last_7_days
    context['chart_data'] = sales_data
    
    return render(request, 'dashboard.html', context)

@login_required
def staff_list(request):
    if not (request.user.role == 'admin' or request.user.is_superuser):
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    staff = User.objects.filter(role='staff').order_by('-date_joined')
    return render(request, 'accounts/staff_list.html', {'staff': staff})

@login_required
def staff_create(request):
    if not (request.user.role == 'admin' or request.user.is_superuser):
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        n = request.POST.get('full_name')
        ph = request.POST.get('phone')
        
        if User.objects.filter(username=u).exists():
            messages.error(request, "Username already exists.")
        else:
            User.objects.create_user(username=u, password=p, role='staff', first_name=n, phone=ph)
            messages.success(request, f"Staff account for {n} created.")
            return redirect('staff_list')
    return render(request, 'accounts/staff_form.html')

@login_required
def staff_toggle(request, pk):
    if not (request.user.role == 'admin' or request.user.is_superuser):
        return redirect('dashboard')
    staff = get_object_or_404(User, pk=pk)
    staff.is_active = not staff.is_active
    staff.save()
    messages.success(request, f"Status updated for {staff.first_name}.")
    return redirect('staff_list')
