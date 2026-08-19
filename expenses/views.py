from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Expense
from django.db.models import Sum

def admin_required(view_func):
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.role == 'admin' or request.user.is_superuser):
            messages.error(request, "Access denied. Admin only.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@login_required
@admin_required
def expense_list(request):
    expenses = Expense.objects.all().order_by('-date')
    total_expense = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    return render(request, 'expenses/expense_list.html', {'expenses': expenses, 'total_expense': total_expense})

@login_required
@admin_required
def expense_create(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        amount = request.POST.get('amount')
        date = request.POST.get('date')
        notes = request.POST.get('notes')
        
        Expense.objects.create(
            title=title, amount=amount, date=date, notes=notes, created_by=request.user
        )
        messages.success(request, f"Expense '{title}' added.")
        return redirect('expense_list')
    return render(request, 'expenses/expense_form.html')

@login_required
@admin_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    expense.delete()
    messages.success(request, "Expense deleted.")
    return redirect('expense_list')
