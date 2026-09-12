from django.db import models
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal
from .models import Medicine, DamagedStock, Bill, BillItem

def dashboard_view(request):
    medicines = Medicine.objects.all()
    today = date.today()
    expiring_threshold = today + timedelta(days=60)
    
    expired_list = [m for m in medicines if m.is_expired]
    near_expiry_list = [m for m in medicines if today <= m.expiry_date <= expiring_threshold]
    low_stock_count = sum(1 for m in medicines if m.is_low_stock)
    
    recent_bills = Bill.objects.all().order_by('-id')[:5]
    total_revenue = sum(b.total_amount for b in Bill.objects.all())

    context = {
        'total_medicines': medicines.count(),
        'expired_count': len(expired_list),
        'near_expiry_count': len(near_expiry_list),
        'near_expiry_list': near_expiry_list[:5],
        'low_stock_count': low_stock_count,
        'recent_bills': recent_bills,
        'total_revenue': total_revenue,
    }
    return render(request, 'dashboard.html', context)

def medicine_list_view(request):
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    stock_status = request.GET.get('stock_status', '').strip()
    
    medicines = Medicine.objects.all().order_by('-id')
    
    if query:
        medicines = medicines.filter(
            models.Q(name__icontains=query) |
            models.Q(generic_name__icontains=query) |
            models.Q(batch_no__icontains=query) |
            models.Q(brand__icontains=query)
        )
    if category:
        medicines = medicines.filter(category=category)
    if stock_status == 'low':
        medicines = [m for m in medicines if m.is_low_stock]
    elif stock_status == 'expired':
        medicines = [m for m in medicines if m.is_expired]
    elif stock_status == 'near_expiry':
        medicines = [m for m in medicines if m.is_near_expiry]

    return render(request, 'medicine_list.html', {
        'medicines': medicines,
        'query': query,
        'category': category,
        'stock_status': stock_status,
        'categories': Medicine.CATEGORY_CHOICES
    })

def generic_substitute_view(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk)
    substitutes = []
    if medicine.generic_name:
        substitutes = Medicine.objects.filter(
            generic_name__iexact=medicine.generic_name.strip()
        ).exclude(pk=medicine.pk).filter(quantity__gt=0)

    return render(request, 'generic_substitutes.html', {
        'medicine': medicine,
        'substitutes': substitutes
    })

def damaged_stock_view(request):
    medicines = Medicine.objects.all().order_by('name')
    damaged_records = DamagedStock.objects.all().order_by('-id')

    if request.method == 'POST':
        med_id = request.POST.get('medicine_id')
        qty = int(request.POST.get('quantity', 0))
        reason = request.POST.get('reason')
        notes = request.POST.get('notes', '')

        medicine = get_object_or_404(Medicine, id=med_id)
        if qty > medicine.quantity:
            messages.error(request, f"Cannot quarantine {qty} units. Only {medicine.quantity} available in main stock!")
            return redirect('damaged_stock')

        # Create record in quarantine bin
        DamagedStock.objects.create(
            medicine=medicine,
            quantity=qty,
            reason=reason,
            notes=notes
        )
        # Deduct from active sellable inventory
        medicine.quantity -= qty
        medicine.save()

        messages.success(request, f"{qty} units of '{medicine.name}' moved to quarantine bin.")
        return redirect('damaged_stock')

    return render(request, 'damage_stock.html', {
        'medicines': medicines,
        'damaged_records': damaged_records,
        'reasons': DamagedStock.REASON_CHOICES
    })

def add_medicine_view(request):
    if request.method == 'POST':
        batch_no = request.POST.get('batch_no')
        if Medicine.objects.filter(batch_no=batch_no).exists():
            messages.error(request, f"Batch number '{batch_no}' already exists!")
            return render(request, 'add_medicine.html', {'categories': Medicine.CATEGORY_CHOICES})
        
        Medicine.objects.create(
            name=request.POST.get('name'),
            generic_name=request.POST.get('generic_name'),
            brand=request.POST.get('brand'),
            category=request.POST.get('category'),
            batch_no=batch_no,
            rack_location=request.POST.get('rack_location'),
            quantity=int(request.POST.get('quantity', 0)),
            cost_price=Decimal(request.POST.get('cost_price', '0.00')),
            selling_price=Decimal(request.POST.get('selling_price', '0.00')),
            expiry_date=request.POST.get('expiry_date')
        )
        messages.success(request, "Medicine registered successfully!")
        return redirect('medicine_list')

    return render(request, 'add_medicine.html', {'categories': Medicine.CATEGORY_CHOICES})

def update_medicine_view(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk)
    if request.method == 'POST':
        new_batch = request.POST.get('batch_no')
        if Medicine.objects.filter(batch_no=new_batch).exclude(pk=medicine.pk).exists():
            messages.error(request, "Batch number already assigned to another medicine!")
            return render(request, 'update_medicine.html', {'medicine': medicine, 'categories': Medicine.CATEGORY_CHOICES})

        medicine.name = request.POST.get('name')
        medicine.generic_name = request.POST.get('generic_name')
        medicine.brand = request.POST.get('brand')
        medicine.category = request.POST.get('category')
        medicine.batch_no = new_batch
        medicine.rack_location = request.POST.get('rack_location')
        medicine.quantity = int(request.POST.get('quantity', 0))
        medicine.cost_price = Decimal(request.POST.get('cost_price', '0.00'))
        medicine.selling_price = Decimal(request.POST.get('selling_price', '0.00'))
        medicine.expiry_date = request.POST.get('expiry_date')
        medicine.save()
        messages.success(request, f"'{medicine.name}' updated successfully!")
        return redirect('medicine_list')

    return render(request, 'update_medicine.html', {'medicine': medicine, 'categories': Medicine.CATEGORY_CHOICES})

def delete_medicine_view(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk)
    if request.method == 'POST':
        med_name = medicine.name
        medicine.delete()
        messages.success(request, f"Medicine '{med_name}' deleted.")
        return redirect('medicine_list')
    return render(request, 'delete_medicine.html', {'medicine': medicine})

def pos_billing_view(request):
    medicines = Medicine.objects.filter(quantity__gt=0).order_by('name')
    if request.method == 'POST':
        cust_name = request.POST.get('customer_name')
        cust_phone = request.POST.get('customer_phone')
        doc_name = request.POST.get('doctor_name')
        med_id = request.POST.get('medicine_id')
        qty = int(request.POST.get('quantity', 1))

        medicine = get_object_or_404(Medicine, id=med_id)
        if qty > medicine.quantity:
            messages.error(request, f"Insufficient stock! Only {medicine.quantity} units available.")
            return render(request, 'pos_billing.html', {'medicines': medicines})

        unit_price = medicine.selling_price
        total_price = unit_price * qty

        bill = Bill.objects.create(
            customer_name=cust_name,
            customer_phone=cust_phone,
            doctor_name=doc_name,
            total_amount=total_price
        )

        BillItem.objects.create(
            bill=bill,
            medicine=medicine,
            quantity=qty,
            unit_price=unit_price,
            total_price=total_price
        )

        medicine.quantity -= qty
        medicine.save()

        messages.success(request, f"Invoice #{bill.id} generated!")
        return redirect('invoice', bill_id=bill.id)

    return render(request, 'pos_billing.html', {'medicines': medicines})

def invoice_view(request, bill_id):
    bill = get_object_or_404(Bill, id=bill_id)
    return render(request, 'invoice.html', {'bill': bill})