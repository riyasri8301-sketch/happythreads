from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db import transaction
from django.contrib import messages
from .models import Customer, Bill, BillItem
from products.models import Product, StockMovement
import json
import datetime
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch

@login_required
def bill_create(request):
    products = Product.objects.filter(quantity__gt=0)
    return render(request, 'billing/bill_create.html', {'products': products})

@login_required
def bill_list(request):
    query = request.GET.get('q', '')
    bills = Bill.objects.all().order_by('-created_at')
    if query:
        bills = bills.filter(bill_number__icontains=query) | bills.filter(customer__phone__icontains=query) | bills.filter(customer__name__icontains=query)
    return render(request, 'billing/bill_list.html', {'bills': bills, 'query': query})

# AJAX APIs
@login_required
def get_customer(request, phone):
    try:
        customer = Customer.objects.get(phone=phone)
        return JsonResponse({'success': True, 'name': customer.name, 'address': customer.address})
    except Customer.DoesNotExist:
        return JsonResponse({'success': False})

@login_required
def get_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return JsonResponse({
        'id': product.id,
        'name': product.name,
        'size': product.size,
        'color': product.color,
        'price': float(product.price),
        'stock': product.quantity
    })

@login_required
@transaction.atomic
def save_bill(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        
        # 1. Handle Customer
        customer_phone = data.get('customer_phone')
        customer_name = data.get('customer_name')
        customer_address = data.get('customer_address')
        
        customer, created = Customer.objects.get_or_create(
            phone=customer_phone,
            defaults={'name': customer_name, 'address': customer_address}
        )
        
        # 2. Generate Bill Number HT-YYYYMMDD-0001
        today_str = datetime.date.today().strftime('%Y%m%d')
        last_bill = Bill.objects.filter(bill_number__contains=today_str).order_by('-id').first()
        if last_bill:
            last_no = int(last_bill.bill_number.split('-')[-1])
            new_no = str(last_no + 1).zfill(4)
        else:
            new_no = "0001"
        bill_number = f"HT-{today_str}-{new_no}"
        
        # 3. Create Bill
        bill = Bill.objects.create(
            bill_number=bill_number,
            customer=customer,
            subtotal=data.get('subtotal'),
            discount=data.get('discount', 0),
            grand_total=data.get('grand_total'),
            payment_method=data.get('payment_method', 'Cash'),
            created_by=request.user
        )
        
        # 4. Create Items & Update Stock
        items = data.get('items', [])
        for item in items:
            product = Product.objects.get(id=item['id'])
            qty = int(item['quantity'])
            
            # Stock Reduction
            if product.quantity < qty:
                raise Exception(f"Insufficient stock for {product.name}")
            
            product.quantity -= qty
            product.save()
            
            # Stock Movement record
            StockMovement.objects.create(
                product=product, quantity_change=-qty, type='sale', reference=bill_number
            )
            
            # Bill Item
            BillItem.objects.create(
                bill=bill,
                product=product,
                product_name=product.name,
                size=product.size,
                color=product.color,
                price=item['price'],
                quantity=qty,
                total=item['total']
            )
            
        return JsonResponse({'success': True, 'bill_id': bill.id, 'bill_number': bill_number})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@login_required
def generate_pdf(request, pk):
    bill = get_object_or_404(Bill, pk=pk)
    items = bill.items.all()
    
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Header
    p.setFont("Helvetica-Bold", 16)
    p.drawCentredString(width/2, height-50, "HappyThreads.Store")
    p.setFont("Helvetica", 10)
    p.drawCentredString(width/2, height-65, "Premium Billing & Inventory Solutions")
    
    # Bill Info
    p.setFont("Helvetica-Bold", 10)
    p.drawString(50, height-100, f"Bill No: {bill.bill_number}")
    p.drawString(450, height-100, f"Date: {bill.created_at.strftime('%d-%m-%Y %H:%M')}")
    
    p.drawString(50, height-120, f"Customer: {bill.customer.name}")
    p.drawString(50, height-135, f"Phone: {bill.customer.phone}")
    
    # Table Header
    p.line(50, height-150, 550, height-150)
    p.drawString(50, height-165, "Product")
    p.drawString(250, height-165, "Qty")
    p.drawString(350, height-165, "Price")
    p.drawString(450, height-165, "Total")
    p.line(50, height-175, 550, height-175)
    
    y = height-190
    for item in items:
        p.setFont("Helvetica", 10)
        p.drawString(50, y, f"{item.product_name} ({item.size})")
        p.drawString(250, y, str(item.quantity))
        p.drawString(350, y, f"INR {item.price}")
        p.drawString(450, y, f"INR {item.total}")
        y -= 20
        if y < 50:
            p.showPage()
            y = height-50

    # Summary
    p.line(50, y, 550, y)
    y -= 25
    p.setFont("Helvetica-Bold", 12)
    p.drawString(350, y, "Grand Total:")
    p.drawString(450, y, f"INR {bill.grand_total}")
    
    y -= 40
    p.setFont("Helvetica-Oblique", 8)
    p.drawCentredString(width/2, y, "Thank you for shopping with HappyThreads!")
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')
