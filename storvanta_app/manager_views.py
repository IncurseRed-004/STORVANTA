import csv
from django.http import HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import ProtectedError, F, Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from storvanta_app.decorators import manager_or_admin_required
from storvanta_app.forms import CategoryForm, SupplierForm, ProductForm, PurchaseForm
from storvanta_app.models import Category, Supplier, Product, Purchase, Sale
from django.db.models import Q


@manager_or_admin_required
def category_list(request):
    categories = Category.objects.all()
    return render(request, 'manager/category_list.html', {'categories': categories})


@manager_or_admin_required
def add_category(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category Added Successfully")
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'form.html', {'form': form, 'title': 'Add Category'})


@manager_or_admin_required
def category_edit(request,pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method =="POST":
        form = CategoryForm(request.POST, instance =category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category Edited Successfully")
            return redirect('category_list')
    else:
        form =CategoryForm(instance=category)
    return render(request, 'form.html', {'form': form, 'title': f"Edit {category.name}"})


@manager_or_admin_required
def supplier_list(request):
    suppliers = Supplier.objects.all()
    return render(request, 'manager/supplier_list.html', {'suppliers': suppliers})


@manager_or_admin_required
def supplier_create(request):
    if request.method == "POST":
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Supplier Added Successfully")
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    return render(request, 'form.html', {'form': form, 'title': 'Add Supplier'})

@manager_or_admin_required
def supplier_edit(request,pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method =="POST":
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, "Supplier Edited Successfully")
            return redirect('supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'form.html', {'form': form, 'title': f"Edit {supplier.name}"})

@login_required(login_url='login')
def product_list(request):
    search = request.GET.get('search','').strip()
    total_products =Product.objects.count()
    products = Product.objects.select_related('category', 'supplier').all()

    if search:
        products =products.filter(
            Q(name__icontains=search) |
            Q(sku__icontains=search) |
            Q(category__name__icontains=search) |
            Q(supplier__name__icontains=search)
        )


    return render(request, 'manager/product_list.html', {
        'products': products ,
        'search': search ,
        'total_products': total_products,

    })


@manager_or_admin_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Product Added Successfully")
            return redirect('product_list')
    else:
        form = ProductForm()
    return render(request, 'form.html', {'form': form, 'title': 'Add Product'})


@manager_or_admin_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product edited successfully")
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'form.html', {'form': form, 'title': f'Edit {product.name}'})


@manager_or_admin_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        product.delete()
        messages.success(request, "Product deleted successfully")
    except ProtectedError:
        messages.error(request, f"Cannot delete '{product.name}' because it has related purchase records.")
    return redirect('product_list')


@manager_or_admin_required
def purchase_list(request):
    start_date =request.GET.get('start_date', '')
    end_date =request.GET.get('end_date', '')
    purchases = Purchase.objects.select_related('product', 'supplier', 'purchased_by').all()

    if start_date:
        purchases = purchases.filter(created_at__date__gte=start_date)
    if end_date:
        purchases = purchases.filter(created_at__date__lte=end_date)

    return render(request, 'manager/purchase_list.html', {
        'purchases': purchases,
        'start_date':start_date,
        'end_date':end_date,
    })


@manager_or_admin_required
def purchase_create(request):
    if request.method == "POST":
        form = PurchaseForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                purchase = form.save(commit=False)
                purchase.purchased_by = request.user
                purchase.save()

                product = Product.objects.select_for_update().get(pk=purchase.product.pk)
                product.stock_quantity += purchase.quantity
                product.save()

            messages.success(request, f"Recorded purchase of {purchase.quantity} x {product.name}. Stock updated.")
            return redirect('purchase_list')
    else:
        initial ={}
        product_id = request.GET.get("product")
        if product_id:
            product=Product.objects.filter(pk=product_id).first()
            if product:
                initial ={
                    "product": product,
                    "supplier": product.supplier,
                }
        form = PurchaseForm(initial=initial)

    return render(request, 'form.html', {'form': form, 'title': 'Record Purchase'})


@manager_or_admin_required
@require_POST
def purchase_cancel(request,pk):
    with transaction.atomic():
        purchase=get_object_or_404(Purchase,pk=pk)
        product =Product.objects.select_for_update().get(pk=purchase.product.pk)

        if product.stock_quantity < purchase.quantity:
            messages.error(request, "Cannot cancel purchase due to less than stock quantity.")
            return redirect('purchase_list')

        product.stock_quantity -= purchase.quantity
        product.save()
        purchase.delete()

    messages.success(request, f"Purchase #{pk} cancelled and stock reversed.")
    return redirect('purchase_list')


@manager_or_admin_required
def stock_movements(request):
    purchases =Purchase.objects.select_related(
        'product','purchased_by',
    ).order_by("-created_at")[:20]
    sales = Sale.objects.select_related(
        'product','sold_by'
    ).order_by('-created_at')[:20]

    # Per-product totals
    purchased_per_item =(
        Purchase.objects.values("product__name")
        .annotate(total_qty=Sum("quantity"))
        .order_by("-total_qty")
    )
    sold_per_item =(
        Sale.objects.values("product__name")
        .annotate(total_qty=Sum("quantity"))
        .order_by("-total_qty")
    )

    total_purchased = Purchase.objects.aggregate(total=Sum("quantity"))["total"] or 0
    total_sold = Sale.objects.aggregate(total=Sum("quantity"))["total"] or 0

    return render(request, 'manager/stock_movements.html',{
        'purchases': purchases,"sales":sales,
        "purchased_per_item": purchased_per_item,
        "sold_per_item": sold_per_item,
        "total_purchased": total_purchased,
        "total_sold": total_sold,
    })

@manager_or_admin_required
def export_purchases_csv(request):
    response =HttpResponse(content_type='text/csv')
    response['Content-Disposition'] ='attachment; filename="purchases_report.csv"'

    writer = csv.writer(response)
    writer.writerow(["ID", "Product", "Supplier", "Quantity", "Unit Cost", "Total Cost", "Recorded By", "Date"])
    for p in Purchase.objects.select_related('product','supplier','purchased_by'):
        writer.writerow(([
            p.id,
            p.product.name,
            p.supplier.name if p.supplier else "-",
            p.quantity,
            p.unit_cost,
            p.total_cost,
            p.purchased_by.username if p.purchased_by else "-",
            p.created_at
        ]))
    return response

@manager_or_admin_required
def export_low_stock_csv(request):
    response =HttpResponse(content_type="text/csv")
    response["content-disposition"] ='attachment; filename="low_stock_report.csv"'

    writer = csv.writer(response)
    writer.writerow(["SKU","Product","Category","Supplier","Current Stock","Reorder Level"])

    low_products =Product.objects.select_related('category','supplier').filter(
        stock_quantity__lte=F("reorder_level")
    )
    for prod in low_products:
        writer.writerow([
            prod.sku,
            prod.name,
            prod.category.name,
            prod.supplier.name if prod.supplier else "—",
            prod.stock_quantity,
            prod.reorder_level,
        ])
    return response