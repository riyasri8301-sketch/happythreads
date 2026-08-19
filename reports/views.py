from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from billing.models import Bill, BillItem
from products.models import Product
from expenses.models import Expense
from django.db.models import Sum, Count, F
import datetime

def admin_required(view_func):
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.role == 'admin' or request.user.is_superuser):
            messages.error(request, "Access denied. Admin only.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@login_required
@admin_required
def sales_reports(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    bills = Bill.objects.all()
    if start_date:
        bills = bills.filter(date__gte=start_date)
    if end_date:
        bills = bills.filter(date__lte=end_date)
        
    summary = bills.aggregate(
        total_sales=Sum('grand_total'),
        total_bills=Count('id'),
        total_discount=Sum('discount')
    )
    
    # Category wise sales
    category_sales = BillItem.objects.filter(bill__in=bills).values('product__category').annotate(
        total_qty=Sum('quantity'),
        total_amt=Sum('total')
    ).order_by('-total_amt')
    
    # Expenses in same period
    expenses = Expense.objects.all()
    if start_date:
        expenses = expenses.filter(date__gte=start_date)
    if end_date:
        expenses = expenses.filter(date__lte=end_date)
    total_expenses = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    
    net_profit = (summary['total_sales'] or 0) - total_expenses

    context = {
        'bills': bills.order_by('-created_at')[:20],
        'summary': summary,
        'category_sales': category_sales,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'reports/sales_reports.html', context)

@login_required
@admin_required
def stock_worth(request):
    products = Product.objects.all().annotate(
        worth=F('price') * F('quantity')
    ).order_by('-worth')
    
    total_worth = products.aggregate(total=Sum(F('price') * F('quantity')))['total'] or 0
    total_items = products.aggregate(total=Sum('quantity'))['total'] or 0
    
    return render(request, 'reports/stock_worth.html', {
        'products': products,
        'total_worth': total_worth,
        'total_items': total_items
    })
